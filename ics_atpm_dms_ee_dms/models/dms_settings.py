# -*- coding: utf-8 -*-
from odoo import api, fields, models

PARAM_BASE_GLOBAL         = "ics.dms.base_url.global"
PARAM_OUTBOUND_KEY_GLOB   = "ics.dms.api_key.outbound.global"
PARAM_INBOUND_KEY_GLOB    = "ics.dms.api_key.inbound.global"

# NEW: peer login params
PARAM_PEER_DB             = "ics.dms.peer.db"
PARAM_PEER_LOGIN          = "ics.dms.peer.login"
PARAM_PEER_PASSWORD       = "ics.dms.peer.password"

class IcsDmsSettings(models.Model):
    _name = "ics.dms.settings"
    _description = "DMS Integration Settings (store in ICP)"
    _inherit = ["mail.thread"]
    _rec_name = "name"

    name = fields.Char(default="DMS Integration", required=True, tracking=True)
    base_url = fields.Char(string="Peer Base URL", tracking=True)
    outbound_api_key = fields.Char(string="Outbound API Key", tracking=True)
    inbound_api_key  = fields.Char(string="Inbound Expected Key", tracking=True)
    push_enabled = fields.Boolean(default=True, tracking=True)
    pull_enabled = fields.Boolean(default=True, tracking=True)

    # NEW: peer auth/session fields
    peer_db       = fields.Char(string="Peer DB", tracking=True)
    peer_login    = fields.Char(string="Peer Login", tracking=True)
    peer_password = fields.Char(string="Peer Password", tracking=True)

    _sql_constraints = [('name_unique', 'unique(name)', 'Configuration name must be unique.')]

    @api.model
    def create(self, vals):
        rec = super().create(vals)
        rec._sync_to_icp()
        return rec

    def write(self, vals):
        res = super().write(vals)
        self._sync_to_icp()
        return res

    def _sync_to_icp(self):
        """Persist the latest config to ir.config_parameter (global scope)."""
        ICP = self.env['ir.config_parameter'].sudo()
        for rec in self:
            if rec.base_url is not None:
                ICP.set_param(PARAM_BASE_GLOBAL, rec.base_url or "")
            if rec.outbound_api_key is not None:
                ICP.set_param(PARAM_OUTBOUND_KEY_GLOB, rec.outbound_api_key or "")
            if rec.inbound_api_key is not None:
                ICP.set_param(PARAM_INBOUND_KEY_GLOB, rec.inbound_api_key or "")

            # NEW: sync peer db/login/password
            if rec.peer_db is not None:
                ICP.set_param(PARAM_PEER_DB, rec.peer_db or "")
            if rec.peer_login is not None:
                ICP.set_param(PARAM_PEER_LOGIN, rec.peer_login or "")
            if rec.peer_password is not None:
                # store as plain text like standard Odoo configs; encrypt in KMS/Vault if needed
                ICP.set_param(PARAM_PEER_PASSWORD, rec.peer_password or "")

    @api.model
    def get_global_conf(self):
        """Existing helper used by your connector."""
        ICP = self.env['ir.config_parameter'].sudo()
        base = (ICP.get_param(PARAM_BASE_GLOBAL) or "").rstrip('/')
        k_out = ICP.get_param(PARAM_OUTBOUND_KEY_GLOB) or ""
        k_in  = ICP.get_param(PARAM_INBOUND_KEY_GLOB) or ""
        return base, k_out, k_in

    # NEW: getter for peer login (used by connector._get_login_conf)
    @api.model
    def get_peer_login_conf(self):
        ICP = self.env['ir.config_parameter'].sudo()
        return {
            "db": ICP.get_param(PARAM_PEER_DB) or "",
            "login": ICP.get_param(PARAM_PEER_LOGIN) or "",
            "password": ICP.get_param(PARAM_PEER_PASSWORD) or "",
        }