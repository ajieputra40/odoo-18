from odoo import models, _
from odoo.exceptions import UserError

class SoDownPayment(models.Model):
    _inherit = 'so.downpayment'

    def _get_config_account_for_payment_type(self):
        self.ensure_one()
        if not self.payment_type:
            raise UserError(_("Please set Payment Type first."))

        if self.payment_type == 'booking_fee':
            account = self.company_id.booking_fee_account_id
            if not account:
                raise UserError(_("Please configure 'SO Booking Fee Account' in Accounting Settings."))
            return account

        if self.payment_type == 'down_payment':
            account = self.company_id.dp_account_id
            if not account:
                raise UserError(_("Please configure 'SO DP Account' in Accounting Settings."))
            return account

        raise UserError(_("Unknown Payment Type: %s") % self.payment_type)

    def action_register_payment(self, ctx=None):
        self.ensure_one()
        action = super().action_register_payment(ctx=ctx)

        acc = self._get_config_account_for_payment_type()
        ctx_action = (action.get('context') or {}).copy()
        ctx_action.update({
            'active_id': self.id,
            'active_ids': [self.id],
            'default_destination_account_id': acc.id,
        })
        action['context'] = ctx_action
        return action