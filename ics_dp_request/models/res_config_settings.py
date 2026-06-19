# -*- coding: utf-8 -*-

from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    dp_account_id = fields.Many2one(
        'account.account',
        string='SO DP Account',
        readonly=False,
        related='company_id.dp_account_id',
        help="Default account to post customer downpayments"
    )
    booking_fee_account_id = fields.Many2one(
        'account.account',
        string='SO Booking Fee Account',
        readonly=False,
        related='company_id.booking_fee_account_id',
        help="Default account to post customer booking fee"
    )
    dp_journal_id = fields.Many2one(
        'account.journal',
        string='SO DP Journal',
        readonly=False,
        related='company_id.dp_journal_id',
        help="Default journal when create journal entry"
    )
