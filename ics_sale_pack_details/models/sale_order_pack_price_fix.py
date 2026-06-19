from odoo import models

class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _create_invoices(self, grouped=False, final=False, date=None):
        moves = super()._create_invoices(grouped=grouped, final=final, date=date)

        for move in moves:
            for il in move.invoice_line_ids:
                sl = il.sale_line_ids[:1]
                if not sl:
                    continue
                if sl.product_id and sl.product_id.product_tmpl_id.is_pack:
                    if not il.price_unit or il.price_unit == 0:
                        il.price_unit = sl.price_unit

            if hasattr(move, "_recompute_tax_lines"):
                move._recompute_tax_lines()
            if hasattr(move, "_recompute_payment_terms_lines"):
                move._recompute_payment_terms_lines()
            if hasattr(move, "_onchange_invoice_line_ids"):
                move._onchange_invoice_line_ids()

            if hasattr(move, "_recompute_dynamic_lines"):
                try:
                    move._recompute_dynamic_lines(recompute_all_taxes=True)
                except Exception:
                    pass

        return moves
