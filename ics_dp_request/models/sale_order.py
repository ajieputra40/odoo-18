# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    dp_sale_order_ids = fields.One2many(
        'so.downpayment', 'sale_order_id', string='DP Sale Orders')
    count_dp_sale_order_ids = fields.Integer(
        compute="_compute_downpayment")
    dp_journal_ids = fields.Many2many(
        "account.journal",
        string="Downpayment Method",
        compute="_compute_downpayment"
    )
    dp_transfer_to_ids = fields.Many2many(
        "res.partner.bank",
        string="Transfer To",
        compute="_compute_downpayment"
    )
    dp_amount_total = fields.Monetary(
        "Downpayment Amount",
        currency_field='currency_id',
        compute="_compute_downpayment"
    )

    @api.depends('dp_sale_order_ids')
    def _compute_downpayment(self):
        for order in self:
            order.count_dp_sale_order_ids = order.dp_amount_total = 0
            order.dp_journal_ids = order.dp_transfer_to_ids = False
            order.count_dp_sale_order_ids = len(order.dp_sale_order_ids.ids)
            if order.dp_sale_order_ids:
                order.dp_journal_ids = order.dp_sale_order_ids.mapped(
                    "journal_id.id")
                order.dp_transfer_to_ids = order.dp_sale_order_ids.mapped(
                    "transfer_to_id.id")
                order.dp_amount_total = sum(order.dp_sale_order_ids.mapped(
                    "amount"))

    def action_create_down_payment(self):
        self.ensure_one()
        downpayment_vals = self._prepare_vals_downpayment()
        return {
            'name': 'Booking Fee & DP',
            'type': 'ir.actions.act_window',
            'res_model': 'so.downpayment',
            'view_mode': 'form',
            'view_id': self.env.ref('ics_dp_request.view_so_downpayment_form_pop_up').id,
            'context': downpayment_vals,
            'target': 'new',
        }

    def _prepare_vals_downpayment(self):
        self.ensure_one()
        booking_fee = self.dp_sale_order_ids.filtered(
            lambda dp: dp.payment_type == 'booking_fee' and dp.state != 'cancel'
        )
        vals = {
            'default_sale_order_id': self.id,
            'default_partner_id': self.partner_id.id,
            'default_amount': self.amount_total,
            'default_currency_id': self.currency_id.id,
            'default_date': fields.Date.today(),
            'default_company_id': self.company_id.id,
        }
        if booking_fee:
            vals['default_booking_fee_number_id'] = booking_fee[0].id
            vals['default_amount_booking_fee'] = booking_fee[0].amount

        return vals

    def action_open_down_payment(self):
        self.ensure_one()
        return {
            'name': 'Booking Fee & DP',
            'type': 'ir.actions.act_window',
            'res_model': 'so.downpayment',
            'view_mode': 'list,form',
            'domain': [('sale_order_id', '=', self.id)],
            'target': 'current',
        }

    def _create_invoices(self, grouped=False, final=False, date=None):
        invoices = super(SaleOrder, self)._create_invoices(
            grouped=grouped, final=final, date=date)

        if self.count_dp_sale_order_ids:
            draft_invoices = invoices.filtered(lambda inv: inv.state == 'draft')[:1]
            dp_sale_orders = self.dp_sale_order_ids.filtered(lambda dp: dp.state == 'done')
            dp_sale_orders.write({
                'invoice_id': draft_invoices.id if draft_invoices else False
            })

        return invoices
