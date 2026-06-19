# -*- coding: utf-8 -*-

from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    transfer_journal_id = fields.Many2one(
        'account.journal',
        string='Transfer Journal',
        domain=[('type', '=', 'general')],
        readonly=False,
        related='company_id.transfer_journal_id',
        help="Default journal for creating invoices for approved leasing"
    )
    invoice_journal_id = fields.Many2one(
        'account.journal',
        string='Invoice Journal',
        domain=[('type', '=', 'sale')],
        readonly=False,
        related='company_id.invoice_journal_id',
        help="Default journal for creating invoices for approved leasing"
    )
    account_leasing_id = fields.Many2one(
        'account.account',
        string='Account',
        readonly=False,
        related='company_id.account_leasing_id',
        help="Default account for linking with accounts receivable from Customer to Leasing Account"
    )
    leasing_product_id = fields.Many2one(
        'product.product',
        string='Product',
        readonly=False,
        related='company_id.leasing_product_id',
        help="Default product for creating invoices for approved leasing"
    )
    partner_group_id = fields.Many2one(
        'partner.group',
        string='Partner Group',
        readonly=False,
        related='company_id.partner_group_id',
        help="This partner group will be used as a filter on the leasing_partner_id field"
    )
