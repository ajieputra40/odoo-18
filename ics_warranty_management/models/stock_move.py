# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = 'stock.move'

    is_warranty = fields.Boolean(string='Warranty', default=False)
    qty_warranty = fields.Float(string='Warranty Quantity', default=0.0)
    lot_ids = fields.Many2many(
        string='Lot/Serial Number'
    )

    def unlink(self):
        for move in self:
            if move.is_warranty:
                raise ValidationError(_('You cannot delete parts that are marked as Warranty. Product: %s. Please discard the changes.') % move.product_id.display_name)
        return super(StockMove, self).unlink()

    def _check_demand_vs_warranty(self):
        for move in self:
            if move.is_warranty and move.product_uom_qty != move.qty_warranty:
                raise ValidationError(_('Demand must be equal to Warranty Claim Request quantity.'))
