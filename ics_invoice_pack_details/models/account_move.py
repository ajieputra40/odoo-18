# -*- coding: utf-8 -*-
from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    has_any_pack = fields.Boolean(
        string="Has Any Pack",
        default=False,
        readonly=True,
        help="True if invoice relates to pack products (invoice lines or SO Select Pack).",
    )

    pack_detail_ids = fields.One2many(
        "account.move.pack.detail",
        "move_id",
        string="Product Pack Details",
        readonly=True,
        copy=False,
    )

    def _linked_sale_orders(self):
        """Ambil SO yang terkait dengan invoice ini via invoice lines -> sale_line_ids -> order_id."""
        self.ensure_one()
        so = self.env["sale.order"]
        if self.invoice_line_ids:
            so |= self.invoice_line_ids.mapped("sale_line_ids.order_id")
        return so

    def _pack_sources(self):
        """
        Return list (pack_product, qty_multiplier) dari:
        A) Invoice lines yg product pack -> qty = invoice line quantity
        B) SO Select Pack (order.product_pack_ids) -> qty = sum qty pack di invoice lines,
           fallback 1.0 jika pack tsb tidak ada di invoice lines.
        Jika sama, nilai dari invoice lines override.
        """
        self.ensure_one()
        Product = self.env["product.product"]
        sources = {}

        pack_inv_lines = self.invoice_line_ids.filtered(
            lambda l: l.product_id and l.product_id.product_tmpl_id.is_pack
        )
        for line in pack_inv_lines:
            pid = line.product_id.id
            qty = float(getattr(line, "quantity", 0.0) or 0.0)
            sources[pid] = sources.get(pid, 0.0) + qty

        for order in self._linked_sale_orders():
            for pack_product in order.product_pack_ids:
                pid = pack_product.id
                if pid in sources:
                    continue
                qty_in_inv = sum(
                    pack_inv_lines.filtered(lambda l, p=pack_product: l.product_id == p).mapped("quantity")
                )
                sources[pid] = float(qty_in_inv or 1.0)

        return [(Product.browse(pid), qty) for pid, qty in sources.items()]

    def _preview_and_flag(self):
        """Isi preview tab + set flag di form (tanpa simpan DB)."""
        pairs = self._pack_sources()
        self.has_any_pack = bool(pairs)

        cmds = [(5, 0, 0)]
        for pack_product, qty_mult in pairs:
            for pl in pack_product.product_tmpl_id.pack_products_ids:
                comp = pl.product_id
                if not comp:
                    continue
                cmds.append((
                    0, 0, {
                        "pack_product_id": pack_product.id,
                        "product_id": comp.id,
                        "quantity": float(pl.quantity or 0.0) * float(qty_mult or 1.0),
                        "uom_id": comp.uom_id.id or False,
                    }
                ))
        self.pack_detail_ids = cmds

    def _rebuild_pack_details_persist(self):
        """Persist detail ke DB setelah save/create/write."""
        Detail = self.env["account.move.pack.detail"].sudo()
        Detail.search([("move_id", "in", self.ids)]).unlink()

        vals_all = []
        for inv in self:
            pairs = inv._pack_sources()
            inv.has_any_pack = bool(pairs)
            for pack_product, qty_mult in pairs:
                for pl in pack_product.product_tmpl_id.pack_products_ids:
                    comp = pl.product_id
                    if not comp:
                        continue
                    vals_all.append({
                        "move_id": inv.id,
                        "pack_product_id": pack_product.id,
                        "product_id": comp.id,
                        "quantity": float(pl.quantity or 0.0) * float(qty_mult or 1.0),
                        "uom_id": comp.uom_id.id or False,
                    })
        if vals_all:
            Detail.create(vals_all)
        return True

    @api.onchange("invoice_line_ids", "invoice_line_ids.product_id", "invoice_line_ids.quantity")
    def _onchange_invoice_lines(self):
        self._preview_and_flag()

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        moves._rebuild_pack_details_persist()
        return moves

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ("invoice_line_ids",)):
            self._rebuild_pack_details_persist()
        return res


class AccountMovePackDetail(models.Model):
    _name = "account.move.pack.detail"
    _description = "Invoice Pack Detail"
    _order = "move_id, pack_product_id, id"

    move_id = fields.Many2one("account.move", required=True, ondelete="cascade")
    pack_product_id = fields.Many2one("product.product", string="Pack", required=True)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    quantity = fields.Float(string="Qty", digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="UoM")
