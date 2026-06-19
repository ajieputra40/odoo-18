# Copyright 2024 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class RepairOrder(models.Model):
    _inherit = "repair.order"

    repair_service_ids = fields.One2many(
        "repair.service", "repair_id", "Services", copy=True
    )

    @api.onchange('repair_service_ids')
    def _onchange_repair_service_ids(self):
        estimated_costs = []
        for line in self.repair_service_ids:
            taxes = [(6, 0, line.product_id.taxes_id.ids)]
            estimated_costs.append((0, 0, {
                'product_id': line.product_id.id,
                'demand': line.product_uom_qty,
                'uom_id': line.product_uom.id,
                'unit_price': line.product_id.list_price,
                'tax_ids': taxes,
            }))
        self.estimated_cost_ids = [(5, 0, 0)] + estimated_costs

    def action_create_sale_order(self):
        action = super().action_create_sale_order()
        self.repair_service_ids._create_repair_sale_order_line()
        return action

    def _get_product_catalog_domain(self):
        domain = super()._get_product_catalog_domain()

        def _replace_type_filter(part):
            if isinstance(part, tuple) and len(part) >= 3:
                if part[0] == "type" and part[1] == "=" and part[2] == "consu":
                    return ("type", "in", ("consu", "service"))
            if isinstance(part, list):
                return [_replace_type_filter(item) for item in part]
            return part

        return _replace_type_filter(domain)

    def _update_order_line_info(self, product_id, quantity, **kwargs):
        product = self.env["product.product"].browse(product_id)
        if product.type == "service":
            service_line = self.repair_service_ids.filtered(
                lambda line: line.product_id.id == product_id
            )
            if service_line:
                if quantity != 0:
                    service_line.product_uom_qty = quantity
                else:
                    service_line.unlink()
            elif quantity > 0:
                self.env["repair.service"].create(
                    {
                        "repair_id": self.id,
                        "product_id": product_id,
                        "product_uom": product.uom_id.id,
                        "product_uom_qty": quantity,
                    }
                )
            return product.list_price

        return super()._update_order_line_info(product_id, quantity, **kwargs)
