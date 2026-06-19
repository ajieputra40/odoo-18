# -*- coding: utf-8 -*-
from odoo import models, _, fields
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class StockPicking(models.Model):
    _inherit = "stock.picking"

    atpm_registered = fields.Boolean(
        string="ATPM Registered",
        default=False,
        help="If enabled, this delivery order will sync from DMS to ATPM. "
             "If disabled, this DO will not be sent to ATPM."
    )

    atpm_do_sent = fields.Boolean(
        string="ATPM Delivery Sent",
        default=False,
        readonly=True,
        help="Technical flag to prevent duplicate ATPM delivery sync"
    )

    def button_validate(self):
        res = super().button_validate()

        for picking in self:

            if picking.picking_type_code != "outgoing":
                continue

            if not self.env.company.x_atpm_registered:
                continue


            if picking._has_no_posted_invoice():
                raise UserError(_(
                    "Delivery Order cannot be validated because the related invoice "
                    "has not been posted yet."
                ))

            if picking._has_unpaid_invoice():
                raise UserError(_(
                    "Delivery Order cannot be validated because the related invoice "
                    "has not been fully paid."
                ))


            so = picking.sale_id
            if not so:
                continue

            try:
                leasing_status = None
                if hasattr(so, "leasing_request_ids") and so.leasing_request_ids:
                    leasing_status = so.leasing_request_ids[:1].state

                posted_invoices = so.invoice_ids.filtered(
                    lambda inv: inv.state == "posted" and inv.move_type == "out_invoice"
                )

                invoice_line = [
                    {
                        "external_id": f"inv:{self.env.cr.dbname}:{inv.id}",
                        "date": inv.invoice_date.strftime("%Y-%m-%d") if inv.invoice_date else None,
                        "invoice_type": inv.move_type,
                        "journal_entry": inv.name,
                        "amount": inv.amount_total,
                        "payment_status": inv.payment_state,
                        "journal_id": inv.journal_id.id if inv.journal_id else None,
                        "journal_name": inv.journal_id.name if inv.journal_id else None,
                        "journal_code": inv.journal_id.code if inv.journal_id else None,
                    }
                    for inv in posted_invoices
                ]

                payload = {
                    "data": [{
                        "external_id": f"so:{self.env.cr.dbname}:{so.id}",
                        "dms_so": so.name,
                        "id": so.id,
                        "company": so.company_id.name if so.company_id else None,
                        "date_order": so.date_order.strftime("%Y-%m-%d %H:%M:%S") if so.date_order else None,
                        "validity_date": so.validity_date.strftime("%Y-%m-%d") if so.validity_date else None,
                        "partner_external_id": so.partner_id.atpm_id,
                        "order_type": so.order_type,
                        "sales_type": so.sales_type,
                        "leasing_account_id": f"contact:{self.env.cr.dbname}:{so.leasing_account_id.id}"
                            if so.leasing_account_id else None,
                        "untaxed_amount": so.amount_untaxed,
                        "tax_amount": so.amount_tax,
                        "total_amount": so.amount_total,
                        "leasing_status": leasing_status,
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
                            }
                            for line in so.order_line
                        ],
                        "lots": [
                            {
                                "order": so.name,
                                "product": line.product_id.display_name,
                                "quantity": line.quantity or line.product_uom_qty,
                                "uom": line.product_uom_id.name,
                                "lot": line.lot_id.name,
                                "dinamo_number": line.lot_id.engine_number,
                            }
                            for line in picking.move_line_ids
                            if line.lot_id
                        ],
                        "invoice_line": invoice_line,
                    }]
                }

                Connector = self.env["ics.dms.connector"]
                resp = Connector.dms_post(
                    "/ics/dms/v1/delivery_order/upsert",
                    payload
                )

                if not resp:
                    raise UserError(_("No response from ATPM"))

                picking.write({
                    "atpm_do_sent": True,
                    "atpm_registered": True,
                })

                _logger.info(
                    "[DMS→ATPM] DO %s pushed successfully",
                    picking.name
                )

            except Exception as e:
                _logger.exception(
                    "[DMS→ATPM] Failed pushing DO %s",
                    picking.name
                )
                picking.message_post(
                    body=f"Gagal push Delivery Order ke ATPM: {e}"
                )

        return res
    
    def _has_no_posted_invoice(self):
        """Return True if SO has no posted customer invoice"""
        self.ensure_one()
        so = self.sale_id
        if not so:
            return False
        
        posted_customer_invoices = so.invoice_ids.filtered(
            lambda inv: inv.state == "posted" and inv.move_type == "out_invoice"
        )
        return not posted_customer_invoices


    def _has_unpaid_invoice(self):
        """Return True if there is any posted customer invoice not fully paid"""
        self.ensure_one()
        so = self.sale_id
        if not so:
            return False

        posted_customer_invoices = so.invoice_ids.filtered(
            lambda inv: inv.state == "posted" and inv.move_type == "out_invoice"
        )

        return any(
            inv.payment_state not in ("paid", "in_payment")
            for inv in posted_customer_invoices
        )