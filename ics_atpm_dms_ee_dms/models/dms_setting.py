# -*- coding: utf-8 -*-
import secrets
from odoo import api, fields, models

PARAM_BASE_URL = "ics_atpm_dms.base_url"
PARAM_API_KEY = "ics_atpm_dms.api_key"
PARAM_WEBHOOK_SECRET = "ics_atpm_dms.webhook_secret"

class ICSDmsSettings(models.TransientModel):
    _name = "ics.dms.settings"
    _description = "DMS Integration Settings"

    dms_base_url = fields.Char(string="Base URL", placeholder="https://dms.example.com/jsonrpc")
    dms_api_key = fields.Char(string="API Key")
    dms_webhook_secret = fields.Char(string="Webhook Secret")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ICP = self.env["ir.config_parameter"].sudo()
        res.setdefault("dms_base_url", ICP.get_param(PARAM_BASE_URL, default=""))
        res.setdefault("dms_api_key", ICP.get_param(PARAM_API_KEY, default=""))
        res.setdefault("dms_webhook_secret", ICP.get_param(PARAM_WEBHOOK_SECRET, default=""))
        return res

    def action_generate_webhook_secret(self):
        self.ensure_one()
        self.dms_webhook_secret = secrets.token_hex(32)  # 64 hex chars
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": "Secret generated", "message": "Click Save to persist."},
        }

    def action_save(self):
        self.ensure_one()
        ICP = self.env["ir.config_parameter"].sudo()
        ICP.set_param(PARAM_BASE_URL, self.dms_base_url or "")
        ICP.set_param(PARAM_API_KEY, self.dms_api_key or "")
        ICP.set_param(PARAM_WEBHOOK_SECRET, self.dms_webhook_secret or "")
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": "Saved", "message": "DMS Integration settings saved."},
        }
