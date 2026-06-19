# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountMove(models.Model):
    _inherit = 'account.move'

    state = fields.Selection(
        selection_add=[
            ("to_approve", "Waiting Approval"),
        ],
        ondelete={'to_approve': 'set default'}
    )
    status_in_payment = fields.Selection(
        selection_add=[
            ('payment_request', "Payment Request"),
        ]
    )

    def _compute_status_in_payment(self):
        """
        Override to add 'Payment Request' status if any related payment is in 'to_approve' state.
        """
        super(AccountMove, self)._compute_status_in_payment()
        for move in self:
            # Only for vendor bills
            if move.move_type in ('in_invoice'):
                payments = move.matched_payment_ids.filtered(lambda p: p.state == 'to_approve')
                if payments:
                    move.status_in_payment = 'payment_request'
