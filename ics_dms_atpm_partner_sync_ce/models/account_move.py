# -*- coding: utf-8 -*-
from odoo import models, fields, _
from odoo.exceptions import UserError
import logging


_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    atpm_invoice_sent = fields.Boolean(
        string="ATPM Invoice Sent",
        readonly=True,
        help="Technical flag to prevent duplicate ATPM invoice sync."
    )

    def action_post(self):
        res = super().action_post()
        for move in self:
            move._push_repair_invoice_to_atpm()
        return res

    def _get_repair_lot_lines(self, repair_orders):
        repair_moves = repair_orders.mapped("move_ids")
        if "move_id" in repair_orders._fields:
            repair_moves |= repair_orders.mapped("move_id")
        repair_move_lines = repair_moves.mapped("move_line_ids")
        return repair_move_lines or repair_moves

    def _build_lot_payload(self, sale_order):
        pickings = sale_order.picking_ids.filtered(
            lambda p: p.picking_type_code == "outgoing"
        )
        move_lines = pickings.mapped("move_line_ids")
        if not move_lines and sale_order.repair_order_ids:
            move_lines = self._get_repair_lot_lines(sale_order.repair_order_ids)

        lots = []
        for line in move_lines:
            lot = getattr(line, "lot_id", False)
            if not lot:
                continue
            product = getattr(line, "product_id", False)
            uom = getattr(line, "product_uom_id", False) or getattr(line, "product_uom", False)
            qty = (
                getattr(line, "quantity", False)
                or getattr(line, "qty_done", False)
                or getattr(line, "quantity_done", False)
                or getattr(line, "product_uom_qty", False)
            )
            lots.append({
                "order": sale_order.name,
                "product": product.display_name if product else None,
                "quantity": qty,
                "uom": uom.name if uom else None,
                "lot": lot.name,
                "dinamo_number": lot.engine_number,
            })
        return lots

    def _build_atpm_payload(self, sale_order, invoice_lines, leasing_status, minimal_only):
        base_payload = {
            "external_id": f"so:{self.env.cr.dbname}:{sale_order.id}",
            "dms_so": sale_order.name,
            "invoice_line": invoice_lines,
        }
        if minimal_only:
            return {"data": [base_payload]}

        base_payload.update({
            "id": sale_order.id,
            "company": sale_order.company_id.name if sale_order.company_id else None,
            "date_order": sale_order.date_order.strftime("%Y-%m-%d %H:%M:%S")
                if sale_order.date_order else None,
            "validity_date": sale_order.validity_date.strftime("%Y-%m-%d")
                if sale_order.validity_date else None,
            "partner_external_id": sale_order.partner_id.atpm_id,
            "order_type": sale_order.order_type,
            "sales_type": sale_order.sales_type,
            "leasing_account_id": f"contact:{self.env.cr.dbname}:{sale_order.leasing_account_id.id}"
                if sale_order.leasing_account_id else None,
            "untaxed_amount": sale_order.amount_untaxed,
            "tax_amount": sale_order.amount_tax,
            "total_amount": sale_order.amount_total,
            "leasing_status": leasing_status,
            "repair_order": ", ".join(sale_order.mapped("repair_order_ids.name")),
            "order_line": [
                {
                    "product_external_id": line.product_id.x_external_id,
                    "category_external_id": line.product_id.commercial_category,
                    "product_name": line.product_id.name,
                    "product_uom_qty": line.product_uom_qty,
                    "product_uom_external_id": line.product_uom.x_external_id,
                    "price_unit": line.price_unit,
                    "discount": line.discount,
                    "taxes": [
                        {
                            "tax_external_id": tax.x_external_id,
                            "tax_name": tax.name,
                            "amount": tax.amount
                        }
                        for tax in line.tax_id
                    ],
                    "amount_subtotal": line.price_subtotal,
                    "amount_total": line.price_total,
                    "amount_tax": line.price_tax,
                    "discount_fixed": line.discount_fixed,
                }
                for line in sale_order.order_line
                if not getattr(line, "display_type", False)
                or getattr(line, "display_type", False) == "product"
            ],
            "lots": self._build_lot_payload(sale_order),
        })
        return {"data": [base_payload]}

    def _push_repair_invoice_to_atpm(self):
        self.ensure_one()
        if self.move_type != "out_invoice":
            return
        if self.atpm_invoice_sent:
            return

        if not self.env.company.x_atpm_registered:
            return

        sale_orders = self.invoice_line_ids.mapped("sale_line_ids.order_id")
        sale_orders = sale_orders.filtered(lambda so: so.repair_order_ids)
        if not sale_orders:
            return

        Connector = self.env["ics.dms.connector"]
        for so in sale_orders:
            try:
                all_invoices = so.invoice_ids.filtered(
                    lambda inv: inv.move_type == "out_invoice"
                )
                posted_invoices = all_invoices.filtered(
                    lambda inv: inv.state == "posted"
                )
                leasing_status = None
                if hasattr(so, "leasing_request_ids") and so.leasing_request_ids:
                    leasing_status = so.leasing_request_ids[:1].state

                invoice_lines = [
                    {
                        "date": inv.invoice_date.strftime("%Y-%m-%d")
                            if inv.invoice_date else None,
                        "invoice_type": 'customer_invoice',
                        "journal_entry": inv.name,
                        "amount": inv.amount_total,
                        "payment_status": 'paid' if inv.payment_state == 'paid' else 'post',
                    }
                    for inv in posted_invoices
                ]

                payload = self._build_atpm_payload(
                    so,
                    invoice_lines,
                    leasing_status,
                    minimal_only=(len(all_invoices) > 1),
                )

                resp = Connector.dms_post(
                    "/ics/dms/v1/delivery_order/upsert",
                    payload
                )

                if not resp:
                    raise UserError(_("No response from ATPM"))

                self.message_post(
                    body=_("Repair invoice sent to ATPM for Sales Order %s.") % so.name
                )
                self.atpm_invoice_sent = True

                _logger.info(
                    "[DMS→ATPM] Repair invoice %s pushed for SO %s",
                    self.name, so.name
                )
            except Exception as e:
                _logger.exception(
                    "[DMS→ATPM] Failed pushing repair invoice %s for SO %s",
                    self.name, so.name
                )
                self.message_post(
                    body=_("Gagal push invoice repair ke ATPM: %s") % e
                )
