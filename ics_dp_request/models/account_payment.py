# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    dp_sale_id = fields.Many2one(
        comodel_name='so.downpayment',
        string='Booking Fee & DP',
        help='Reference to the related sales order downpayment.'
    )

    @api.depends('journal_id', 'partner_id', 'partner_type')
    def _compute_destination_account_id(self):
        res = super()._compute_destination_account_id()
        for pay in self:
            if pay.dp_sale_id:
                pay.destination_account_id = pay.company_id.dp_account_id.id if pay.company_id.dp_account_id else False
        return res
