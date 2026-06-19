# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.tools.float_utils import float_round


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    sales_cash_rounding_id = fields.Many2one(
        'account.cash.rounding',
        string='Cash Rounding Method',
        default=lambda self: self.env.company.cash_rounding_default_id,
        help='Cash rounding method applied to this sales order total.',
    )
    amount_rounding = fields.Monetary(
        string='Rounding',
        compute='_compute_amount_rounding',
        store=True,
        currency_field='currency_id',
    )
    amount_total_rounded = fields.Monetary(
        string='Total',
        compute='_compute_amount_rounding',
        store=True,
        currency_field='currency_id',
    )

    @api.depends('amount_total', 'sales_cash_rounding_id', 'currency_id')
    def _compute_amount_rounding(self):
        for order in self:
            rounding_amount = 0.0
            total = order.amount_total
            cash_rounding = order.sales_cash_rounding_id
            if cash_rounding and cash_rounding.rounding:
                rounded_total = float_round(
                    total,
                    precision_rounding=cash_rounding.rounding,
                    rounding_method=cash_rounding.rounding_method or 'HALF-UP',
                )
                rounding_amount = rounded_total - total
            order.amount_rounding = rounding_amount
            order.amount_total_rounded = total + rounding_amount

    @api.depends(
        'amount_total',
        'amount_untaxed',
        'currency_id',
        'company_id',
        'date_order',
        'order_line.price_subtotal',
        'order_line.price_total',
        'order_line.tax_id',
        'sales_cash_rounding_id',
    )
    def _compute_tax_totals(self):
        super()._compute_tax_totals()
        for order in self:
            totals = order.tax_totals
            if not totals:
                continue
            if totals.get('cash_rounding_base_amount_currency'):
                continue

            rounding_currency = order.amount_total_rounded - order.amount_total
            if not order.sales_cash_rounding_id or order.currency_id.is_zero(rounding_currency):
                continue

            company = order.company_id
            rounding_company = rounding_currency
            if order.currency_id != company.currency_id:
                rounding_company = order.currency_id._convert(
                    rounding_currency,
                    company.currency_id,
                    company,
                    order.date_order or fields.Date.context_today(order),
                )

            totals = dict(totals)
            totals['cash_rounding_base_amount_currency'] = rounding_currency
            totals['cash_rounding_base_amount'] = rounding_company
            totals['total_amount_currency'] = totals.get('total_amount_currency', order.amount_total) + rounding_currency
            totals['total_amount'] = totals.get('total_amount', order.amount_total) + rounding_company
            order.tax_totals = totals
