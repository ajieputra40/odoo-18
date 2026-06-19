from odoo import models, fields, api, _
import logging
from odoo.exceptions import UserError, ValidationError


_logger = logging.getLogger(__name__)

class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    atpm_registered = fields.Boolean(string="ATPM Registered", readonly=True)

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        company = self.env.company

        if company.x_atpm_company:
            res["partner_id"] = company.x_atpm_company.id

        return res

    def button_confirm(self):
        res = super().button_confirm()

        for order in self:
            try:
                order._push_to_atpm()
            except Exception as e:
                _logger.exception("[ATPM PUSH] Failed for PO %s", order.name)
                order.message_post(body=f"❌ Failed to push to ATPM: {e}")
        return res

    def _push_to_atpm(self):
        Connector = self.env["ics.dms.connector"]

        for order in self:
            partner_name = (order.partner_id.name or "").lower()
            
            if not any(keyword in partner_name for keyword in ["dinamika"]):
                _logger.info(
                    "[ATPM PUSH] Skipped PO %s because partner '%s' is not Dinamika/ATPM",
                    order.name, order.partner_id.name
                )
                continue
            
            payload = {
                "dms_po": order.name,
                "dms_id": order.id,
                "external_id": f"po:{self.env.cr.dbname}:{order.id}",
                "name": order.name,
                "date_order": str(order.date_order),
                "validity_date": str(order.date_planned) if order.date_planned else None,
                "partner_external_id": self.env.company.id,
                "notes": "ATPM Registered",
                "atpm_warranty": order.atpm_warranty, 
                "order_line": [
                    {
                        "product_external_id": l.product_id.x_external_id,
                        "product_name": l.product_id.name,
                        "product_uom_qty": l.product_qty,
                        "price_unit": l.price_unit,
                        "discount": l.discount,
                        "taxes": [
                            {
                                "tax_external_id": tax.x_external_id,
                                "tax_name": tax.name,
                                "tax_amount": tax.amount,
                                "tax_type": tax.type_tax_use,
                            }
                            for tax in l.taxes_id
                        ] if l.taxes_id else [],
                    }
                    for l in order.order_line
                ],
            }


            _logger.info("[ATPM PUSH] Sending PO %s to ATPM: %s", order.name, payload)
            resp = Connector.dms_post("/ics/dms/v1/sale_order/upsert", {"data": [payload]})
            if resp:
                order.atpm_registered = True
                order.message_post(body=f"✅ Successfully pushed PO {order.name} to ATPM")