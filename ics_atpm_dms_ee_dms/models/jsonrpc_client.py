# -*- coding: utf-8 -*-
import json, requests, uuid
from odoo import models

class ICSJsonRpcClient(models.AbstractModel):
    _name = "ics.jsonrpc.client"
    _description = "ICS JSON-RPC client utils (ATPM → DMS)"

    def _get_conf(self):
        ICP = self.env["ir.config_parameter"].sudo()
        return {
            "base_url": ICP.get_param("ics_atpm_dms.base_url", default=""),
            "api_key":  ICP.get_param("ics_atpm_dms.api_key", default=""),
        }

    def jsonrpc(self, method, params=None, timeout=10):
        conf = self._get_conf()
        url = conf["base_url"] or ""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {conf['api_key']}",
        }
        body = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": method, "params": params or {}}
        resp = requests.post(url, headers=headers, data=json.dumps(body), timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and "error" in data:
            raise Exception(data["error"])
        return data.get("result")
