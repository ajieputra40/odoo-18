# -*- coding: utf-8 -*-
import hmac, hashlib, time, json
from odoo import http
from odoo.http import request

HEADER_SIG = "X-Signature"   # format: sha256=<hexdigest>
HEADER_TS  = "X-Timestamp"   # epoch seconds
CLOCK_SKEW = 300             # 5 minutes

def _compute_sig(secret: str, ts: str, body_bytes: bytes) -> str:
    msg = (ts + ".").encode() + body_bytes
    return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()

class ICSDmsInboundWebhook(http.Controller):
    @http.route("/dms/webhook", type="json", auth="public", csrf=False, methods=["POST"])
    def dms_webhook(self, **kwargs):
        """Endpoint menerima webhook dari DMS (Community)."""
        ICP = request.env["ir.config_parameter"].sudo()
        secret = ICP.get_param("ics_atpm_dms.webhook_secret", default="") or ""
        raw = request.httprequest.data or b"{}"
        ts = request.httprequest.headers.get(HEADER_TS, "")
        sig = request.httprequest.headers.get(HEADER_SIG, "")

        # Validasi dasar
        try:
            ts_i = int(ts)
        except Exception:
            return {"ok": False, "error": "Bad timestamp"}
        if abs(int(time.time()) - ts_i) > CLOCK_SKEW:
            return {"ok": False, "error": "Clock skew"}

        expected = _compute_sig(secret, ts, raw)
        if not sig.startswith("sha256=") or sig[7:] != expected:
            return {"ok": False, "error": "Bad signature"}

        payload = request.jsonrequest or {}
        # Enqueue ke job sederhana (model lokal)
        request.env["ics.webhook.job"].sudo().create({
            "direction": "in",
            "event": payload.get("event"),
            "payload": json.dumps(payload),
            "status": "queued",
        })
        # Balas cepat, proses di cron
        return {"ok": True}
