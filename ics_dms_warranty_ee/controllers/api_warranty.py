# -*- coding: utf-8 -*-
import hashlib
import hmac
import json
import logging

from odoo import fields, http, _
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)


class WarrantyAPIController(http.Controller):

    @http.route("/api/warranty/new", type="json", auth="none", methods=["POST"], csrf=False)
    def warranty_new(self, **kwargs):
        raw_body = request.httprequest.data or b""
        body_text = raw_body.decode("utf-8") if raw_body else ""
        ok, message, status = self._validate_signature(raw_body)
        if not ok:
            return self._json_response({"status": "error", "message": message}, status or 401)

        try:
            payload = json.loads(body_text) if body_text else {}
        except ValueError:
            return self._json_response({"status": "error", "message": "Invalid JSON payload"}, 400)
        Warranty = request.env["dms.warranty"].sudo()
        try:
            record = Warranty.upsert_from_payload(payload)
        except ValidationError as exc:
            return self._json_response({"status": "error", "message": exc.name or str(exc)}, 400)
        except Exception as exc:  # pragma: no cover - logged for operators
            _logger.exception("Unexpected error while processing warranty payload: %s", exc)
            return self._json_response({"status": "error", "message": "Internal server error"}, 500)

        return self._json_response({"status": "ok", "atpm_warranty_id": record.id}, 201)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _validate_signature(self, raw_body):
        headers = request.httprequest.headers
        key_id = headers.get("X-DMS-Key") or headers.get("X-Dms-Key")
        signature = headers.get("X-DMS-Signature") or headers.get("X-Dms-Signature")
        timestamp = headers.get("X-DMS-Timestamp") or headers.get("X-Timestamp")

        ICP = request.env["ir.config_parameter"].sudo()
        expected_key = ICP.get_param("ics.dms.peer.login") or "default"
        secret = ICP.get_param("ics.dms.api_key.inbound.global") or ""

        if not secret:
            _logger.error("Inbound API key not configured for warranty endpoint")
            return False, "Inbound key not configured", 503
        if expected_key and key_id and key_id != expected_key:
            return False, "Invalid key identifier", 401
        if not timestamp or not signature:
            return False, "Missing authentication headers", 401

        try:
            parsed = fields.Datetime.from_string(timestamp)
        except Exception:
            return False, "Invalid timestamp", 401

        delta = abs((fields.Datetime.now() - parsed).total_seconds())
        if delta > 600:
            return False, "Timestamp outside allowable window", 401

        message = f"{timestamp}.{raw_body.decode('utf-8')}"
        expected_sig = hmac.new(
            secret.encode("utf-8"),
            msg=message.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, signature):
            return False, "Invalid signature", 401
        return True, None, None

    def _json_response(self, payload, status=200):
        response = request.make_json_response(payload)
        response.status_code = status
        return response
