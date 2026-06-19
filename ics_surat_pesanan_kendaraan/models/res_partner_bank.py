# -*- coding: utf-8 -*-

from odoo import fields, models


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    branch = fields.Char(string='Branch', default='', help="Branch of the bank.")
