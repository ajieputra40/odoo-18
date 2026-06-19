# -*- coding: utf-8 -*-
from odoo import models, api


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.depends('qty_invoiced', 'qty_delivered', 'product_uom_qty', 'order_id.state')
    def _compute_qty_to_invoice(self):
        super(SaleOrderLine, self)._compute_qty_to_invoice()
        for line in self.filtered(lambda l: l.product_id.product_tmpl_id.is_pack):
            if line.order_id.state in ['sale', 'done']:
                line.qty_to_invoice = line.product_uom_qty - line.qty_invoiced
            else:
                line.qty_to_invoice = 0

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        if self.product_id and self.product_id.product_tmpl_id.is_pack:
            res["price_unit"] = self.price_unit
        return res