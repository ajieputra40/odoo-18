# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    warranty_expense_account_id = fields.Many2one(
        'account.account',
        string='Warranty Expense Account',
        help='Account used for warranty expenses.'
    )
    warranty_liabilities_account_id = fields.Many2one(
        'account.account',
        string='Warranty Liabilities Account',
        help='Account used for warranty liabilities.'
    )
    warranty_journal_id = fields.Many2one(
        'account.journal',
        string='Warranty Journal',
        help='Journal used for warranty transactions.'
    )
