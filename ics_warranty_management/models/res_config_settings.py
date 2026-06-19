# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    warranty_expense_account_id = fields.Many2one(
        'account.account',
        string='Warranty Expense Account',
        required=True,
        related='company_id.warranty_expense_account_id',
        readonly=False,
    )
    warranty_liabilities_account_id = fields.Many2one(
        'account.account',
        string='Warranty Liabilities Account',
        required=True,
        related='company_id.warranty_liabilities_account_id',
        readonly=False,
    )
    warranty_journal_id = fields.Many2one(
        'account.journal',
        string='Warranty Journal',
        required=True,
        related='company_id.warranty_journal_id',
        readonly=False,
    )
