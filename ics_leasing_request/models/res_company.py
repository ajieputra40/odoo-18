# -*- coding: utf-8 -*-

from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    transfer_journal_id = fields.Many2one(
        'account.journal',
        string='Transfer Journal',
        help="Default journal for creating invoices for approved leasing"
    )
    invoice_journal_id = fields.Many2one(
        'account.journal',
        string='Invoice Journal',
        help="Default journal for creating invoices for approved leasing"
    )
    account_leasing_id = fields.Many2one(
        'account.account',
        string='Account',
        help="Default account for linking with accounts receivable from Customer to Leasing Account"
    )
    leasing_product_id = fields.Many2one(
        'product.product',
        string='Product',
        help="Default product for creating invoices for approved leasing"
    )
    partner_group_id = fields.Many2one(
        'partner.group',
        string='Partner Group',
        help="This partner group will be used as a filter on the leasing_partner_id field"
    )
