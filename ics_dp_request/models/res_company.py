# -*- coding: utf-8 -*-

from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    dp_account_id = fields.Many2one(
        'account.account',
        string='SO DP Account',
        help="Default account to post customer downpayments"
    )
    booking_fee_account_id = fields.Many2one(
        'account.account',
        string='SO Booking Fee Account',
        help="Default account to post customer bookingfee"
    )
    dp_journal_id = fields.Many2one(
        'account.journal',
        string='SO DP Journal',
        help="Default journal when create journal entry"
    )
