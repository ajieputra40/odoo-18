# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class SODownpayment(models.Model):
    _inherit = 'so.downpayment'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        ondelete='restrict',
        index=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        compute='_compute_currency_id',
        store=True,
        readonly=True
    )

    @api.depends('sale_order_id', 'sale_order_id.currency_id')
    def _compute_currency_id(self):
        for rec in self:
            rec.currency_id = rec.sale_order_id.currency_id or rec.env.company.currency_id
