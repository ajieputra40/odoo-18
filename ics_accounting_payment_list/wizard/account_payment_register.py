# -*- coding: utf-8 -*-

from odoo import models


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    def _create_payments(self):
        payments = super()._create_payments()
        move_ids = False
        active_ids = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        if active_model == 'account.move.line' and active_ids:
            move_lines = self.env['account.move.line'].browse(active_ids)
            move_ids = move_lines.mapped('move_id')

        if move_ids:
            for move in move_ids:
                self.env['payment.list'].create({
                    'move_id': move.id,
                    'payment_id': payments.id if payments else False,
                    'account_id': self.journal_id.default_account_id.id if self.journal_id and self.journal_id.default_account_id else False,
                    'name': move.name,
                    'currency_id': move.currency_id.id if move.currency_id else False,
                    'amount_currency': self.amount,
                    'debit': self.amount if self.amount > 0 else 0.0,
                    'credit': self.amount if self.amount < 0 else 0.0,
                    'full_reconcile_name': '',
                })
        return payments