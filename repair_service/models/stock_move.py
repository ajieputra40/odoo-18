# Copyright 2024 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _repair_service_vals_from_move(self, product, vals, repair_id):
        return {
            "repair_id": repair_id,
            "product_id": product.id,
            "product_uom": vals.get("product_uom") or product.uom_id.id,
            "product_uom_qty": vals.get("product_uom_qty", 0.0),
        }

    def _create_or_update_repair_service(self, product, vals, repair_id):
        service_line = self.env["repair.service"].search(
            [("repair_id", "=", repair_id), ("product_id", "=", product.id)],
            limit=1,
        )
        if service_line:
            service_line.product_uom_qty = vals.get(
                "product_uom_qty", service_line.product_uom_qty
            )
            if vals.get("product_uom"):
                service_line.product_uom = vals["product_uom"]
        else:
            self.env["repair.service"].create(
                self._repair_service_vals_from_move(product, vals, repair_id)
            )

    @api.model_create_multi
    def create(self, vals_list):
        filtered_vals_list = []
        for vals in vals_list:
            repair_id = vals.get("repair_id")
            product_id = vals.get("product_id")
            if repair_id and product_id:
                product = self.env["product.product"].browse(product_id)
                if product.type == "service":
                    self._create_or_update_repair_service(product, vals, repair_id)
                    continue
            filtered_vals_list.append(vals)
        if not filtered_vals_list:
            return self.env["stock.move"]
        return super().create(filtered_vals_list)

    def write(self, vals):
        product_id = vals.get("product_id")
        if product_id:
            product = self.env["product.product"].browse(product_id)
            service_moves = self.filtered(
                lambda move: move.repair_id and product.type == "service"
            )
            if service_moves:
                for move in service_moves:
                    self._create_or_update_repair_service(
                        product, vals, move.repair_id.id
                    )
                service_moves.unlink()
                remaining = self - service_moves
                if remaining:
                    return super(StockMove, remaining).write(vals)
                return True
        return super().write(vals)
