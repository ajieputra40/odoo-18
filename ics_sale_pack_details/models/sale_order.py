# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    pack_detail_ids = fields.One2many(
        "sale.order.pack.detail",
        "order_id",
        string="Product Pack Details",
        readonly=True,
        copy=False,
    )

    @api.onchange('product_pack_ids')
    def onchange_product_pack_ids(self):
        """Perform actions when the selected pack product changes."""
        if self.product_pack_ids:
            new_order_lines = []
            for rec in self.product_pack_ids:
                product_already_added = any(
                    line.product_id.id == rec._origin.id for line in
                    self.order_line)
                if not product_already_added:
                    new_order_lines.append((0, 0, {
                        'product_id': rec.id,
                        'name': rec.name,
                        'product_uom_qty': 1,
                        'price_unit': rec.list_price,
                    }))
                    self.order_line = new_order_lines
        elif not self.product_pack_ids:
            self.order_line = [(5, 0, 0)]

    def action_confirm(self):
        res = super().action_confirm()

        for order in self:
            for picking in order.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):

                pack_moves = picking.move_ids_without_package.filtered(
                    lambda m: m.product_id.product_tmpl_id.is_pack
                )
                if pack_moves:
                    pack_moves._action_cancel()
                    pack_moves.unlink()

                pack_sol_lines = order.order_line.filtered(lambda l: l.product_id.product_tmpl_id.is_pack)
                if not pack_sol_lines:
                    continue

                pack_to_comp_ids = {
                    sol: set(sol.product_id.pack_products_ids.mapped('product_id').ids)
                    for sol in pack_sol_lines
                }

                comp_moves = picking.move_ids_without_package.filtered(
                    lambda m: not m.product_id.product_tmpl_id.is_pack and not m.sale_line_id
                )

                for move in comp_moves:
                    for sol, comp_ids in pack_to_comp_ids.items():
                        if move.product_id.id in comp_ids:
                            move.sale_line_id = sol.id
                            break  

        return res

    def _build_pack_detail_vals(self):
        vals_list = []
        for order in self:
            for pack_product in order.product_pack_ids:
                tmpl = pack_product.product_tmpl_id
                for pl in tmpl.pack_products_ids:
                    product = pl.product_id
                    if not product:
                        continue
                    vals_list.append({
                        "order_id": order.id,
                        "pack_product_id": pack_product.id,
                        "product_id": product.id,
                        "quantity": float(pl.quantity or 0.0),
                        "uom_id": product.uom_id.id if product.uom_id else False,
                    })
        return vals_list

    def _rebuild_pack_details_persist(self):
        Detail = self.env["sale.order.pack.detail"].sudo()
        Detail.search([("order_id", "in", self.ids)]).unlink()
        vals_all = []
        for order in self:
            for pack_product in order.product_pack_ids:
                tmpl = pack_product.product_tmpl_id
                for pl in tmpl.pack_products_ids:
                    product = pl.product_id
                    if not product:
                        continue
                    vals_all.append({
                        "order_id": order.id,
                        "pack_product_id": pack_product.id,
                        "product_id": product.id,
                        "quantity": float(pl.quantity or 0.0),
                        "uom_id": product.uom_id.id if product.uom_id else False,
                    })
        if vals_all:
            Detail.create(vals_all)
        return True

    @api.onchange("product_pack_ids")
    def _onchange_product_pack_ids_build_details(self):
        if not self:
            return
        cmds = [(5, 0, 0)]
        for pack_product in self.product_pack_ids:
            tmpl = pack_product.product_tmpl_id
            for pl in tmpl.pack_products_ids:
                product = pl.product_id
                if not product:
                    continue
                cmds.append((
                    0, 0, {
                        "pack_product_id": pack_product.id,
                        "product_id": product.id,
                        "quantity": float(pl.quantity or 0.0),
                        "uom_id": product.uom_id.id if product.uom_id else False,
                    }
                ))
        self.pack_detail_ids = cmds

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        orders._rebuild_pack_details_persist()
        return orders

    def write(self, vals):
        res = super().write(vals)
        if "product_pack_ids" in vals or True:
            self._rebuild_pack_details_persist()
        return res


class SaleOrderPackDetail(models.Model):
    _name = "sale.order.pack.detail"
    _description = "Sale Order Pack Detail"
    _order = "order_id, pack_product_id, id"

    order_id = fields.Many2one("sale.order", required=True, ondelete="cascade")
    pack_product_id = fields.Many2one("product.product", string="Pack", required=True)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    quantity = fields.Float(string="Qty", digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="UoM")
