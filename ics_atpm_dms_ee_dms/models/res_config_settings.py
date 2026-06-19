# -*- coding: utf-8 -*-
from odoo import fields, models

PARAM_BASE_GLOBAL        = "ics.dms.base_url.global"
PARAM_OUTBOUND_KEY_GLOB  = "ics.dms.api_key.outbound.global"
PARAM_INBOUND_KEY_GLOB   = "ics.dms.api_key.inbound.global"

# NEW: peer session params
PARAM_PEER_DB            = "ics.dms.peer.db"
PARAM_PEER_LOGIN         = "ics.dms.peer.login"
PARAM_PEER_PASSWORD      = "ics.dms.peer.password"

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ics_dms_base_url = fields.Char(string="Peer Base URL", config_parameter=PARAM_BASE_GLOBAL)
    ics_dms_outbound_key = fields.Char(string="Outbound API Key", config_parameter=PARAM_OUTBOUND_KEY_GLOB)
    ics_dms_inbound_key  = fields.Char(string="Inbound Expected Key", config_parameter=PARAM_INBOUND_KEY_GLOB)

    # NEW: Peer session auth used for /web/session/authenticate
    ics_dms_peer_db       = fields.Char(string="Peer DB", config_parameter=PARAM_PEER_DB)
    ics_dms_peer_login    = fields.Char(string="Peer Login", config_parameter=PARAM_PEER_LOGIN)
    ics_dms_peer_password = fields.Char(string="Peer Password", config_parameter=PARAM_PEER_PASSWORD)