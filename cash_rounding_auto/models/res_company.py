# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    cash_rounding_default_id = fields.Many2one(
        'account.cash.rounding',
        string='Cash Rounding Method (Default)',
        help='Default cash rounding method for sales orders and invoices.',
    )
