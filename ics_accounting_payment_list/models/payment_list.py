from odoo import models, fields, api

class PaymentList(models.Model):
    _name        = 'payment.list'
    _description = 'Payment List'

    # This is still the invoice link (so your tab shows up on the invoice)
    move_id   = fields.Many2one('account.move', string='Invoice', readonly=True)
    # NEW: link back to the payment entry
    payment_id = fields.Many2one('account.move', string='Journal Entry', readonly=True)

    account_id           = fields.Many2one('account.account', string='Account', readonly=True)
    name                 = fields.Char(string='Label', readonly=True)
    currency_id          = fields.Many2one('res.currency', string='Currency', readonly=True)
    amount_currency      = fields.Monetary(string='Amount in Currency', currency_field='currency_id', readonly=True)
    debit                = fields.Monetary(string='Debit',           currency_field='currency_id', readonly=True)
    credit               = fields.Monetary(string='Credit',          currency_field='currency_id', readonly=True)
    full_reconcile_name  = fields.Char(string='Matching', compute="_compute_full_reconcile_name")

    @api.depends('move_id')
    def _compute_full_reconcile_name(self):
        for rec in self:
            matching_number = False
            if rec.move_id:
                # Find AR/AP lines on the invoice/bill
                ar_lines = rec.move_id.line_ids.filtered(
                    lambda l: l.account_id.account_type in ('asset_receivable', 'liability_payable') and l.matching_number
                )
                if ar_lines:
                    # Get the matching number from the first matched line
                    matching_number = ar_lines[0].matching_number
            rec.full_reconcile_name = matching_number