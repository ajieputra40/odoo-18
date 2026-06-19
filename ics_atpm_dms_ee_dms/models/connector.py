# ics_dms_connector.py
# -*- coding: utf-8 -*-
import json, logging, requests
from threading import RLock
from requests.exceptions import RequestException
from odoo import models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# Per-worker in-memory cache (safe enough for requests.Session)
_SESSION_CACHE = {}
_SESSION_LOCK = RLock()

class IcsDmsConnector(models.AbstractModel):
    _name = "ics.dms.connector"
    _description = "DMS Connector (HTTP client)"

    # --- CONFIG ---
    def _get_conf(self):
        base, k_out, _k_in = self.env["ics.dms.settings"].get_global_conf()
        if not base or not k_out:
            raise UserError("Peer Base URL / Outbound API Key belum dikonfigurasi.")
        return base.rstrip("/"), k_out

    def _get_login_conf(self):
        conf = self.env["ics.dms.settings"].sudo().get_peer_login_conf()
        if not conf or not all(conf.get(k) for k in ("db", "login", "password")):
            raise UserError("Peer login config (db/login/password) belum dikonfigurasi.")
        return conf["db"], conf["login"], conf["password"]

    def _headers(self, api_key, is_json=True):
        h = {"x-api-key": api_key}
        if is_json:
            h["Content-Type"] = "application/json"
        return h

    # --- SESSION MANAGEMENT ---
    def _ensure_session(self, timeout=30, force=False):
        """
        Always get a session from the module-level cache (NOT self._dms_session).
        If missing/forced, authenticate and cache it.
        """
        base, _ = self._get_conf()
        key = (self.env.cr.dbname, base)  # isolate per DB + peer base
        with _SESSION_LOCK:
            sess = _SESSION_CACHE.get(key)
            if force or sess is None:
                sess = requests.Session()
                self._authenticate_session(sess, timeout=timeout)
                _SESSION_CACHE[key] = sess
        return sess

    def _authenticate_session(self, session, timeout=30):
        base, _ = self._get_conf()
        db, login, password = self._get_login_conf()
        url = f"{base}/web/session/authenticate"
        payload = {"jsonrpc": "2.0", "params": {"db": db, "login": login, "password": password}}
        r = session.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=timeout)
        self._log("out", "/web/session/authenticate", r.status_code, json.dumps(payload)[:2000], (r.text or "")[:2000])
        try:
            r.raise_for_status()
            data = r.json() if r.text else {}
        except Exception as e:
            raise UserError(f"Gagal authenticate ke peer: {getattr(e, 'args', [str(e)])[0]}")

        if not isinstance(data, dict) or not data.get("result") or not data["result"].get("uid"):
            raise UserError(f"Gagal authenticate ke peer: response tidak valid ({str(data)[:200]})")

    # --- CORE SENDER (always auth first, retry once on 401/403/404) ---
    def _send(self, method, path, *, params=None, payload=None, timeout=30, expect_json=True):
        base, k_out = self._get_conf()
        url = f"{base}/{path.lstrip('/')}"
        sess = self._ensure_session(timeout=timeout)

        def _once(s):
            if method == "GET":
                r = s.get(url, params=params or {}, headers=self._headers(k_out, is_json=False), timeout=timeout)
            else:
                r = s.post(url, json=payload or {}, headers=self._headers(k_out, is_json=True), timeout=timeout)
            meta = {"method": method, "url": r.request.url, "params": params or {}, "payload": payload or {}}
            self._log("out", path, r.status_code, json.dumps(meta, ensure_ascii=False)[:2000], (r.text or "")[:2000])
            return r

        r = _once(sess)
        if r.status_code in (401, 403, 404):
            # re-auth and retry once
            try:
                self._authenticate_session(sess, timeout=timeout)
            except UserError:
                # session might be stale: drop from cache and build a new one
                with _SESSION_LOCK:
                    _SESSION_CACHE.pop((self.env.cr.dbname, base), None)
                sess = self._ensure_session(timeout=timeout, force=True)
            r = _once(sess)

        try:
            r.raise_for_status()
        except RequestException as e:
            snippet = (r.text or "")[:300]
            raise UserError(f"Peer error {r.status_code} {r.reason}: {snippet}")

        if not expect_json:
            return r.text
        if not r.text:
            return {}
        ctype = (r.headers.get("Content-Type") or "").lower()
        if "application/json" not in ctype:
            raise UserError(f"Peer returned non-JSON response (Content-Type={ctype or 'unknown'}): {(r.text or '')[:300]}")
        try:
            return r.json()
        except Exception:
            raise UserError(f"Invalid JSON from peer: {(r.text or '')[:300]}")

    # --- PUBLIC API ---
    def dms_get(self, path, params=None, timeout=30):
        return self._send("GET", path, params=params, timeout=timeout, expect_json=True)

    def dms_post(self, path, payload, timeout=30):
        return self._send("POST", path, payload=payload, timeout=timeout, expect_json=True)

    # --- LOG ---
    def _log(self, direction, endpoint, status, request_payload, response_payload, error_msg=None):
        self.env["ics.dms.log"].sudo().create({
            "direction": direction,
            "endpoint": endpoint,
            "status_code": status or 0,
            "request_payload": request_payload or "",
            "response_payload": response_payload or "",
            "error": error_msg or "",
        })