# -*- coding: utf-8 -*-

from odoo import models


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    def _post_payments(self, to_process, edit_mode=False):
        """
        Split the freshly–created payments in two buckets:
          * those that can be posted right now
          * those that must go through your approval workflow
        """
        to_post_now = []
        to_wait     = []

        # 1) classify each payment
        for vals in to_process:
            payment = vals['payment']
            if payment._needs_approval_before_post():
                to_wait.append(vals)
            else:
                to_post_now.append(vals)

        # 2) send waiting payments into the approval flow
        for vals in to_wait:
            vals['payment'].request_approval()

        # 3) let Odoo do its normal posting for the rest
        if to_post_now:
            super(AccountPaymentRegister, self)._post_payments(to_post_now, edit_mode)
