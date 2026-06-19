# -*- coding: utf-8 -*-
from odoo import api, fields, models

class RepairOrder(models.Model):
    _inherit = "repair.order"

    has_any_pack = fields.Boolean(
        string="Has Any Pack",
        default=False,
        readonly=True,
        help="True if product to repair is a pack or any Parts line uses a pack product.",
    )

    pack_detail_ids = fields.One2many(
        "repair.order.pack.detail",
        "order_id",
        string="Product Pack Details",
        readonly=True,
        copy=False,
    )

    def action_create_sale_order(self):
        res = super().action_create_sale_order()
        # collect unique product ids marked as pack
        product_ids = list(set(self.move_ids.filtered('is_pack').mapped('product_id.id')))
        if product_ids and self.sale_order_id:
            self.sale_order_id.write({
                'product_pack_ids': [(4, pid) for pid in product_ids]
            })
        return res

    def _pack_sources(self):
        self.ensure_one()
        sources = {}

        if self.product_id and self.product_id.product_tmpl_id.is_pack:
            sources[self.product_id.id] = float(getattr(self, "product_qty", 1.0) or 1.0)

        moves = self.move_ids
        if moves:
            pack_moves = moves.filtered(lambda m: m.product_id and m.product_id.product_tmpl_id.is_pack)
            for pack_product in pack_moves.mapped("product_id"):
                qty_mult = sum(
                    pack_moves.filtered(lambda mm, p=pack_product: mm.product_id == p).mapped("product_uom_qty")
                ) or 1.0
                sources[pack_product.id] = float(qty_mult)

        return [(self.env["product.product"].browse(pid), qty) for pid, qty in sources.items()]

    def _preview_and_flag(self):
        pairs = self._pack_sources()
        self.has_any_pack = bool(pairs)

        cmds = [(5, 0, 0)]
        for pack_product, qty_mult in pairs:
            for pl in pack_product.product_tmpl_id.pack_products_ids:
                comp = pl.product_id
                if not comp:
                    continue
                cmds.append((0, 0, {
                    "pack_product_id": pack_product.id,
                    "product_id": comp.id,
                    "quantity": float(pl.quantity or 0.0) * float(qty_mult or 1.0),
                    "uom_id": comp.uom_id.id or False,
                }))
        self.pack_detail_ids = cmds

    def _rebuild_pack_details_persist(self):
        Detail = self.env["repair.order.pack.detail"].sudo()
        Detail.search([("order_id", "in", self.ids)]).unlink()

        vals_all = []
        for order in self:
            pairs = order._pack_sources()
            order.has_any_pack = bool(pairs)  
            for pack_product, qty_mult in pairs:
                for pl in pack_product.product_tmpl_id.pack_products_ids:
                    comp = pl.product_id
                    if not comp:
                        continue
                    vals_all.append({
                        "order_id": order.id,
                        "pack_product_id": pack_product.id,
                        "product_id": comp.id,
                        "quantity": float(pl.quantity or 0.0) * float(qty_mult or 1.0),
                        "uom_id": comp.uom_id.id or False,
                    })
        if vals_all:
            Detail.create(vals_all)
        return True

    @api.onchange("product_id", "product_qty")
    def _onchange_header(self):
        self._preview_and_flag()

    @api.onchange("move_ids", "move_ids.product_id", "move_ids.product_uom_qty")
    def _onchange_parts(self):
        self._preview_and_flag()

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        orders._rebuild_pack_details_persist()
        return orders

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ("product_id", "product_qty", "move_ids")):
            self._rebuild_pack_details_persist()
        return res


class RepairOrderPackDetail(models.Model):
    _name = "repair.order.pack.detail"
    _description = "Repair Order Pack Detail"
    _order = "order_id, pack_product_id, id"

    order_id = fields.Many2one("repair.order", required=True, ondelete="cascade")
    pack_product_id = fields.Many2one("product.product", string="Pack", required=True)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    quantity = fields.Float(string="Qty", digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="UoM")
