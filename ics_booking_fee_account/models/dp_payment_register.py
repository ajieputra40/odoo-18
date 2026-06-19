from odoo import models, api

class DpPaymentRegister(models.Model):
    _inherit = 'dp.payment.register'

    @api.model
    def _get_active_dp(self):
        aid = self.env.context.get('active_id') or (self.env.context.get('active_ids') or [False])[0]
        return self.env['so.downpayment'].browse(aid).exists()

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if not res.get('destination_account_id'):
            dp = self._get_active_dp()
            if dp:
                res['destination_account_id'] = dp._get_config_account_for_payment_type().id
        return res

    @api.onchange('journal_id')
    def _onchange_journal_destination_account(self):
        dp = self._get_active_dp()
        if dp:
            expected = dp._get_config_account_for_payment_type()
            if not self.destination_account_id or self.destination_account_id != expected:
                self.destination_account_id = expected
