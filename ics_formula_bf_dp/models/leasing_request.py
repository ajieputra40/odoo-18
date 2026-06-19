# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class LeasingRequest(models.Model):
    _inherit = 'leasing.request'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        ondelete='restrict',
        index=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
    )

    unit_price = fields.Monetary(
        string='Unit Price',
        required=True,
        currency_field='currency_id'
    )

    downpayment_ids = fields.Many2many(
        'so.downpayment',
        'leasing_request_downpayment_rel',
        'leasing_request_id',
        'downpayment_id',
        string='Booking Fee & Down Payment',
        help=_('Select one or more booking fee / down payment records associated with the sales order.'),
    )

    down_payment_amount = fields.Monetary(
        string='Booking Fee & DP Amount',
        compute='_compute_down_payment_amount',
        store=True,
        readonly=True,
        help=_('Sum of the total amounts from all selected booking fee / down payment records.'),
        currency_field='currency_id',
    )

    amount = fields.Monetary(
        string='Leasing Amount',
        compute='_compute_leasing_amount',
        store=True,
        readonly=True,
        currency_field='currency_id'
    )

    @api.depends('unit_price', 'down_payment_amount')
    def _compute_leasing_amount(self):
        for rec in self:
            unit = rec.unit_price or 0.0
            dp = rec.down_payment_amount or 0.0
            rec.amount = unit - dp

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        """
        - Sinkronisasi currency dengan SO.
        - Filter domain downpayment_id agar hanya DP dari SO terpilih.
        - Auto-pick DP bila di SO hanya ada 1 DP.
        - Jika DP sekarang tidak match SO, reset ke False.
        """
        for rec in self:
            if rec.sale_order_id and rec.sale_order_id.currency_id:
                rec.currency_id = rec.sale_order_id.currency_id
            elif not rec.currency_id:
                rec.currency_id = rec.env.company.currency_id

            if rec.sale_order_id:
                dom_py = [
                    ('sale_order_id', '=', rec.sale_order_id.id),
                    ('payment_type', 'in', ('down_payment', 'booking_fee')),
                    ('state', '!=', 'cancel'),
                ]
            else:
                dom_py = [('id', '=', 0)]

            if rec.downpayment_ids and any(dp.sale_order_id != rec.sale_order_id for dp in rec.downpayment_ids):
                rec.downpayment_ids = False

            if rec.sale_order_id:
                dps = rec.env['so.downpayment'].search(dom_py, limit=2)
                if len(dps) == 1:
                    rec.downpayment_ids = dps
                else:
                    rec.downpayment_ids = False
            else:
                rec.downpayment_ids = False

        dom_ui = [
            ('sale_order_id', '=', self.sale_order_id.id),
            ('payment_type', 'in', ('down_payment', 'booking_fee')),
            ('state', '!=', 'cancel'),
        ] if self.sale_order_id else [('id', '=', 0)]
        return {'domain': {'downpayment_ids': dom_ui}}

    @api.model
    def create(self, vals):
        rec = super().create(vals)
        if rec.sale_order_id and not rec.downpayment_ids:
            dom_py = [
                ('sale_order_id', '=', rec.sale_order_id.id),
                ('payment_type', 'in', ('down_payment', 'booking_fee')),
                ('state', '!=', 'cancel'),
            ]
            dps = rec.env['so.downpayment'].search(dom_py, limit=2)
            if len(dps) == 1:
                rec.downpayment_ids = dps
        return rec

    @api.depends('downpayment_ids.amount')
    def _compute_down_payment_amount(self):
        for rec in self:
            rec.down_payment_amount = sum(rec.downpayment_ids.mapped('amount'))
