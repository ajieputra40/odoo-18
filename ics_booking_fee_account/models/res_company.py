# -*- coding: utf-8 -*-

from odoo import models, fields

class ResCompany(models.Model):
    _inherit = "res.company"

    dp_booking_fee_account_id = fields.Many2one(
        "account.account",
        string="SO Booking Fee Account",
        check_company=True,
        help="Default COA used when posting Booking Fee transactions.",
    )
