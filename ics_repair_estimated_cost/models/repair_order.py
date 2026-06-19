# -*- coding: utf-8 -*-

from odoo import api, fields, models


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    estimated_cost_ids = fields.One2many(
        'repair.estimated.cost',
        'repair_id',
        string='Estimated Costs'
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        related='company_id.currency_id',
    )
    amount_untaxed_estimated = fields.Monetary(
        string='Untaxed Amount (Estimated)',
        compute='_compute_estimated_amounts',
        currency_field='currency_id',
        store=True
    )
    amount_tax_estimated = fields.Monetary(
        string='Taxes (Estimated)',
        compute='_compute_estimated_amounts',
        currency_field='currency_id',
        store=True
    )
    amount_total_estimated = fields.Monetary(
        string='Total (Estimated)',
        compute='_compute_estimated_amounts',
        currency_field='currency_id',
        store=True
    )
    start_repair_date = fields.Datetime(
        string='Start Repair',
        readonly=True,
        copy=False,
    )
    end_repair_date = fields.Datetime(
        string='End Repair',
        readonly=True,
        copy=False,
    )

    @api.depends('estimated_cost_ids.amount', 'estimated_cost_ids.tax_ids')
    def _compute_estimated_amounts(self):
        for order in self:
            amount_untaxed = 0.0
            amount_tax = 0.0
            for line in order.estimated_cost_ids:
                amount_untaxed += line.amount
                taxes = line.tax_ids.compute_all(
                    price_unit=line.unit_price if not line.is_warranty else 0,
                    quantity=line.demand,
                    product=line.product_id,
                    partner=order.partner_id
                )
                amount_tax += sum(t.get('amount', 0.0) for t in taxes.get('taxes', []))
            order.amount_untaxed_estimated = amount_untaxed
            order.amount_tax_estimated = amount_tax
            order.amount_total_estimated = amount_untaxed + amount_tax

    @api.onchange('move_ids')
    def _onchange_move_ids(self):
        estimated_costs = []
        for line in self.move_ids.filtered(lambda l: l.repair_line_type == 'add'):
            taxes = [] if line.is_warranty else [(6, 0, line.product_id.taxes_id.ids)]
            estimated_costs.append((0, 0, {
                'product_id': line.product_id.id,
                'demand': line.product_uom_qty,
                'uom_id': line.product_uom.id,
                'unit_price': line.product_id.list_price,
                'tax_ids': taxes,
                'is_warranty': line.is_warranty, # Set default to False, can be changed by user
            }))
        self.estimated_cost_ids = [(5, 0, 0)] + estimated_costs

    def action_repair_start(self):
        res = super().action_repair_start()
        now = fields.Datetime.now()
        for repair in self:
            repair.start_repair_date = now
        return res

    def action_repair_end(self):
        res = super().action_repair_end()
        now = fields.Datetime.now()
        for repair in self:
            repair.end_repair_date = now
        return res
