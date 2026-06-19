# -*- coding: utf-8 -*-
from odoo import models

class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _prepare_invoice_line(self, **optional_values):
        self.ensure_one()
        res = super()._prepare_invoice_line(**optional_values)

        if getattr(self.product_id, "is_pack", False):
            res["price_unit"] = 0

        order_aa = getattr(self.order_id, "analytic_account_id", False)
        if order_aa:
            aa_id_str = str(order_aa.id)
            dist = dict(res.get("analytic_distribution", {}))
            dist[aa_id_str] = dist.get(aa_id_str, 0) + 100
            res["analytic_distribution"] = dist

        return res
