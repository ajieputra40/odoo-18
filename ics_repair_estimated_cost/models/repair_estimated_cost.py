# -*- coding: utf-8 -*-

from odoo import api, fields, models


class RepairEstimatedCost(models.Model):
    _name = 'repair.estimated.cost'
    _description = 'Repair Estimated Cost'

    repair_id = fields.Many2one(
        'repair.order',
        string='Repair Order'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
    )
    demand = fields.Float(
        string='Demand',
    )
    uom_id = fields.Many2one(
        'uom.uom',
        string='UoM',
    )
    is_warranty = fields.Boolean(
        string='Warranty'
    )
    unit_price = fields.Monetary(
        string='Unit Price',
        currency_field='currency_id',
    )
    tax_ids = fields.Many2many(
        'account.tax',
        string='Taxes',
    )
    amount = fields.Monetary(
        string='Amount',
        compute='_compute_amount',
        currency_field='currency_id',
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='repair_id.currency_id'
    )

    @api.depends('demand', 'unit_price', 'is_warranty')
    def _compute_amount(self):
        for line in self:
            if line.is_warranty:
                line.amount = 0.0
            else:
                line.amount = line.demand * line.unit_price
