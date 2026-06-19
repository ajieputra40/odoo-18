# -*- coding: utf-8 -*-
from odoo import models, fields
from .kontrak import PARAM_TRIGGER_DAYS

class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    kontrak_trigger_days = fields.Integer(
        string="Kontrak Trigger Days",
        default=30,
        config_parameter=PARAM_TRIGGER_DAYS,
        help="Days before x_contract_end_date to auto-create a Kontrak workflow."
    )