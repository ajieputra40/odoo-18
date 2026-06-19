# -*- coding: utf-8 -*-

from odoo import models, fields

class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    booking_fee_account_id = fields.Many2one(
        "account.account",
        string="SO Booking Fee Account",
        related="company_id.dp_booking_fee_account_id",
        readonly=False,
    )
