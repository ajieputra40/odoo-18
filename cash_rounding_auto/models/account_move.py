# -*- coding: utf-8 -*-

from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    invoice_cash_rounding_id = fields.Many2one(
        default=lambda self: self.env.company.cash_rounding_default_id,
    )
