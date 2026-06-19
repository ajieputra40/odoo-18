# -*- coding: utf-8 -*-
import json
from odoo import http
from odoo.http import request

def _json_response(payload, status=200):
    return request.make_response(json.dumps(payload), headers=[("Content-Type", "application/json")], status=status)

def _unauthorized():
    return _json_response({"error": "unauthorized"}, status=401)

class IcsDmsWebhook(http.Controller):

    def _check_auth(self):
        api_key_hdr = request.httprequest.headers.get("X-API-Key")
        _base, _k_out, k_in = request.env["ics.dms.settings"].sudo().get_global_conf()
        return bool(k_in) and api_key_hdr == k_in

    @http.route('/ics/dms/v1/ping', type='json', auth='none', csrf=False, methods=['POST'])
    def ping(self, **kwargs):
        if not self._check_auth():
            return _unauthorized()
        return {"ok": True, "pong": True}
