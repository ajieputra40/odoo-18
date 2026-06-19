# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = "sale.order"

    atpm_registered = fields.Boolean(
        string="ATPM Registered",
        help="If enabled, this Sales Order will be created/updated in ATPM (Enterprise)."
    )
    atpm_so_id = fields.Char(
        string="ATPM Sales Order ID",
        readonly=True, copy=False
    )
    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True,
        help="External identifier for DMS integration (used for upsert)."
    )

    _dms_endpoint_upsert = "/ics/dms/v1/sale_order/upsert"

    def _build_dms_payload(self):
        self.ensure_one()
        return {
            "external_id": f"so:{self.env.cr.dbname}:{self.id}",
            "name": self.name,
            "date_order": self.date_order.strftime("%Y-%m-%d %H:%M:%S") if self.date_order else None,
            "partner_name": self.partner_id.name,
            "partner_email": self.partner_id.email,
            "partner_phone": self.partner_id.phone,
            "amount_total": self.amount_total,
            "currency": self.currency_id.name if self.currency_id else None,
            "state": self.state,
            "active": self.active,
            "order_lines": [
                {
                    "product": line.product_id.display_name,
                    "product_code": line.product_id.default_code,
                    "qty": line.product_uom_qty,
                    "price_unit": line.price_unit,
                    "subtotal": line.price_subtotal,
                    "discount": line.discount,
                    "taxes": [
                        {
                            "tax_external_id": tax.x_external_id,
                            "tax_name": tax.name,
                            "tax_amount": tax.amount,
                            "tax_type": tax.type_tax_use,
                        }
                        for tax in line.tax_id
                    ] if line.tax_id else [],
                }
                for line in self.order_line
            ]
        }

    @api.model
    def create(self, vals):
        record = super().create(vals)
        if record.atpm_registered:
            record._push_to_dms_bulk()
        return record

    def write(self, vals):
        res = super().write(vals)
        to_push = self.filtered(lambda r: r.atpm_registered)
        if to_push:
            to_push._push_to_dms_bulk()
        return res

    def _push_to_dms_bulk(self):
        Connector = self.env["ics.dms.connector"]
        payloads = [rec._build_dms_payload() for rec in self]
        try:
            resp = Connector.dms_post(self._dms_endpoint_upsert, {"data": payloads})
            if not resp:
                raise UserError(_("No response from DMS"))
            _logger.info("[DMS PUSH] %s sales orders pushed successfully", len(payloads))
        except Exception as e:
            _logger.exception("[DMS PUSH] Failed for SOs: %s", e)
            for rec in self:
                rec.message_post(body=f"Gagal push Sales Order ke DMS: {e}")