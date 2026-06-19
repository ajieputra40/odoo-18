# -*- coding: utf-8 -*-
from odoo import api, fields, models

class StockMove(models.Model):
    _inherit = "stock.move"

    is_pack = fields.Boolean(
        string="Pack",
        related="product_id.is_pack",
        store=True,
        readonly=True,
    )

    @api.onchange("product_id", "product_uom_qty")
    def _onchange_repair_parts_refresh_pack_tab(self):
        for move in self:
            if "repair_id" in move._fields and move.repair_id:
                try:
                    move.repair_id._preview_and_flag()
                except Exception:
                    pass

    def _refresh_repair_pack_details_persist(self):
        repairs = self.mapped("repair_id")
        if repairs:
            repairs._rebuild_pack_details_persist()

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        moves._refresh_repair_pack_details_persist()
        return moves

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ("product_id", "product_uom_qty", "repair_id")):
            self._refresh_repair_pack_details_persist()
        return res
