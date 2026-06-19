# -*- coding: utf-8 -*-
from odoo import models
from odoo.tools.float_utils import float_round

class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _compute_qty_delivered(self):
        super()._compute_qty_delivered()

        pack_lines = self.filtered(lambda l: l.product_id and l.product_id.product_tmpl_id.is_pack)
        for line in pack_lines:
            req_per_pack = {}
            for pl in line.product_id.product_tmpl_id.pack_products_ids:
                if pl.product_id and pl.quantity:
                    req_per_pack[pl.product_id.id] = float(pl.quantity)
            if not req_per_pack:
                line.qty_delivered = 0.0
                continue

            delivered_per_comp = {pid: 0.0 for pid in req_per_pack.keys()}
            for mv in line.move_ids.filtered(lambda m: m.state == 'done'):
                pid = mv.product_id.id
                if pid not in delivered_per_comp:
                    continue
                qty_done_in_comp_uom = mv.product_uom._compute_quantity(mv.quantity, mv.product_id.uom_id)
                delivered_per_comp[pid] += qty_done_in_comp_uom

            ratios = [(delivered_per_comp.get(pid, 0.0) / req if req else 0.0) for pid, req in req_per_pack.items()]
            packs_possible = min(ratios) if ratios else 0.0
            rounding = line.product_uom.rounding or 0.01
            line.qty_delivered = float_round(packs_possible, precision_rounding=rounding, rounding_method='DOWN')
