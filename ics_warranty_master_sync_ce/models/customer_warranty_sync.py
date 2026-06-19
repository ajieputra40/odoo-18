# -*- coding: utf-8 -*-
import json
import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

SYNC_TRIGGER_FIELDS = {
    "name",
    "group_id",
    "product_tmpl_id",
    "product_id",
    "lot_id",
    "partner_id",
    "start_date",
    "end_date",
    "sale_id",
    "x_spk_delivery_id",
    "state",
}


class CustomerWarranty(models.Model):
    _inherit = "customer.warranty"

    x_spk_delivery_id = fields.Many2one(
        "stock.picking",
        string="SPK Delivery",
        copy=False,
    )
    x_sync_state = fields.Selection(
        [
            ("never", "Never"),
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("done", "Done"),
            ("failed", "Failed"),
            ("disabled", "Disabled"),
        ],
        string="Warranty Sync State",
        default="never",
        copy=False,
        tracking=True,
    )
    x_sync_attempts = fields.Integer(copy=False, default=0, string="Sync Attempts")
    x_sync_atpm_id = fields.Char(copy=False, string="ATPM Warranty ID")
    x_sync_last_error = fields.Text(copy=False, string="Last Sync Error")
    x_last_sync_at = fields.Datetime(copy=False, string="Last Sync On")
    x_sync_payload = fields.Text(copy=False, string="Last Sync Payload")
    x_sync_queue_id = fields.Many2one(
        "warranty.sync.queue",
        string="Sync Job",
        copy=False,
        readonly=True,
    )

    # ------------------------------------------------------------------
    # ORM hooks
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if self.env.context.get("skip_warranty_sync"):
            return records

        for record, vals in zip(records, vals_list):
            record._sync_queue_after_change(set(vals.keys()))
        return records

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("skip_warranty_sync"):
            return res
        if not vals:
            return res

        changed = set(vals.keys())
        if not changed.intersection(SYNC_TRIGGER_FIELDS):
            return res

        for record in self:
            record._sync_queue_after_change(changed)
        return res

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def action_force_warranty_sync(self):
        for record in self:
            record.with_context(force_warranty_sync=True)._enqueue_sync_job()
        return True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _sync_queue_after_change(self, changed_fields):
        self.ensure_one()
        if not self._sync_is_enabled():
            return
        if self.state == "draft" and not self.env.context.get("force_warranty_sync"):
            return
        ignored = {
            "x_sync_state",
            "x_sync_attempts",
            "x_sync_atpm_id",
            "x_sync_last_error",
            "x_last_sync_at",
            "x_sync_payload",
            "x_sync_queue_id",
        }
        if not changed_fields.difference(ignored) and not self.x_sync_queue_id:
            return
        self._enqueue_sync_job()

    def _sync_is_enabled(self):
        self.ensure_one()
        company = self.company_id
        if not company or not company.atpm_id:
            return False
        return bool(self.x_spk_delivery_id or self.sale_id)

    def _enqueue_sync_job(self):
        self.ensure_one()
        payload = self._prepare_sync_payload()
        if not payload:
            self.with_context(skip_warranty_sync=True).write({
                "x_sync_state": "disabled",
                "x_sync_last_error": "Missing data for payload.",
            })
            return

        payload_json = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        queue_vals = {
            "payload_json": payload_json,
            "state": "pending",
            "last_error": False,
            "retry_count": 0,
            "next_run": fields.Datetime.now(),
        }

        queue = self.x_sync_queue_id
        if queue:
            queue.with_context(skip_warranty_sync=True).write(queue_vals)
        else:
            queue_vals["customer_warranty_id"] = self.id
            queue = self.env["warranty.sync.queue"].sudo().create(queue_vals)

        attempts = queue.retry_count
        self.with_context(skip_warranty_sync=True).write({
            "x_sync_state": "pending",
            "x_sync_attempts": attempts,
            "x_sync_last_error": False,
            "x_sync_queue_id": queue.id,
            "x_sync_payload": payload_json,
        })
        _logger.debug("Warranty %s enqueued for ATPM sync", self.id)

    def _prepare_sync_payload(self):
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id
        if not partner:
            return {}

        group = self.group_id
        product_tmpl = self.product_tmpl_id
        product = self.product_id or product_tmpl.product_variant_id
        lot = self.lot_id

        duration_months = 0
        claim_durations = self.component_line_ids.mapped("duration_months")
        if claim_durations:
            duration_months = max(claim_durations)
        if not duration_months and group:
            duration_months = max(group.component_ids.mapped("duration_months") or [0])

        claim_reference = False
        valid_claim = self.component_line_ids.filtered(lambda c: c.state not in ("cancel",))[:1]
        if valid_claim:
            claim_reference = valid_claim.x_external_reference or valid_claim.name

        warranty_block = {
            "id": self.id,
            "name": self.name,
            "state": self.state,
            "group_id": self._group_identifier(group),
            "group": self._serialize_group(group),
            "product_tmpl_id": self._product_template_identifier(product_tmpl),
            "product_template": self._serialize_product_template(product_tmpl),
            "product_id": self._product_identifier(product),
            "product": self._serialize_product(product),
            "lot_id": lot and (lot.display_name or lot.name) or False,
            "lot": self._serialize_lot(lot),
            "partner_id": partner.id,
            "partner": self._serialize_partner(partner),
            "partner_identifier": self._partner_identifier(partner),
            "sale_id": self._sale_identifier(self.sale_id),
            "sale": self._serialize_sale(self.sale_id),
            "company_id": self.company_id.id if self.company_id else False,
            "company": self._serialize_company(self.company_id),
            "start_date": self.start_date and fields.Date.to_string(self.start_date) or False,
            "end_date": self.end_date and fields.Date.to_string(self.end_date) or False,
            "duration_months": duration_months,
            "serial_number": lot.name if lot else False,
            "dinamo_number": getattr(lot, "x_dinamo_number", False),
            "delivery_ref": self.x_spk_delivery_id.id if self.x_spk_delivery_id else False,
            "claim_reference": claim_reference,
            "dealer": self._serialize_company(self.company_id),
        }

        payload = {
            "warranty": warranty_block,
            "claims": [self._serialize_claim(claim) for claim in self.component_line_ids],
        }
        return payload

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------
    def _serialize_partner(self, partner):
        if not partner:
            return {}
        return {
            "id": partner.id,
            "name": partner.name,
            "vat": partner.vat,
            "email": partner.email,
            "phone": partner.phone or partner.mobile,
            "mobile": partner.mobile,
            "street": partner.street,
            "street2": partner.street2,
            "city": partner.city,
            "zip": partner.zip,
            "country_code": partner.country_id.code if partner.country_id else False,
        }

    def _serialize_group(self, group):
        if not group:
            return {}
        return {
            "id": group.id,
            "name": group.display_name or group.name,
            "atpm_external_id": getattr(group, "atpm_external_id", False),
        }

    def _serialize_product_template(self, template):
        if not template:
            return {}
        return {
            "id": template.id,
            "name": template.name,
            "default_code": template.default_code,
            "atpm_id": getattr(template, "atpm_id", False),
        }

    def _serialize_product(self, product):
        if not product:
            return {}
        return {
            "id": product.id,
            "name": product.display_name or product.name,
            "default_code": product.default_code,
            "atpm_id": getattr(product, "atpm_id", False),
        }

    def _serialize_lot(self, lot):
        if not lot:
            return {}
        return {
            "id": lot.id,
            "name": lot.name,
            "display_name": lot.display_name,
            "dinamo_number": getattr(lot, "x_dinamo_number", False),
        }

    def _serialize_sale(self, sale):
        if not sale:
            return {}
        return {
            "id": sale.id,
            "name": sale.name,
            "display_name": sale.display_name,
            "external_id": getattr(sale, "x_external_id", False),
        }

    def _serialize_company(self, company):
        if not company:
            return {}
        return {
            "id": company.id,
            "atpm_id": company.id,
            "name": company.name,
        }

    def _serialize_component(self, component):
        if not component:
            return {}
        return {
            "id": component.id,
            "name": component.name,
            "external_id": getattr(component, "atpm_external_id", False),
            "duration_months": component.duration_months,
            "odometer_km": component.odometer_km,
        }

    def _serialize_claim(self, claim):
        partner = claim.partner_id.commercial_partner_id or claim.partner_id or self.partner_id.commercial_partner_id
        lot = claim.lot_id
        product_tmpl = claim.product_tmpl_id
        product = claim.product_id
        return {
            "id": claim.id,
            "name": claim.name,
            "state": claim.state,
            "partner_id": claim.partner_id.id if claim.partner_id else False,
            "partner": self._serialize_partner(partner),
            "partner_identifier": self._partner_identifier(partner),
            "component_id": self._component_identifier(claim.component_id),
            "component": self._serialize_component(claim.component_id),
            "odometer_km": claim.odometer_km,
            "duration_months": claim.duration_months,
            "start_date": claim.start_date and fields.Date.to_string(claim.start_date) or False,
            "end_date": claim.end_date and fields.Date.to_string(claim.end_date) or False,
            "group_id": self._group_identifier(claim.group_id),
            "group": self._serialize_group(claim.group_id),
            "product_tmpl_id": self._product_template_identifier(product_tmpl),
            "product_template": self._serialize_product_template(product_tmpl),
            "product_id": self._product_identifier(product),
            "product": self._serialize_product(product),
            "lot_id": lot and (lot.display_name or lot.name) or False,
            "lot": self._serialize_lot(lot),
            "company_id": claim.company_id.id if claim.company_id else False,
            "company": self._serialize_company(claim.company_id),
            "repair_id": getattr(claim, "repair_id", False) and claim.repair_id.id or False,
            "repair": getattr(claim, "repair_id", False) and {"id": claim.repair_id.id, "name": claim.repair_id.name} or {},
            "x_external_reference": getattr(claim, "x_external_reference", False),
            "line_ids": [self._serialize_claim_line(line) for line in claim.line_ids],
        }

    def _serialize_claim_line(self, line):
        product = line.product_id
        currency = line.currency_id
        return {
            "product_id": self._product_identifier(product),
            "product": self._serialize_product(product),
            "quantity": line.quantity,
            "price": line.price,
            "currency_id": currency.id if currency else False,
            "currency": currency.name if currency else False,
        }

    # ------------------------------------------------------------------
    # Identifier helpers
    # ------------------------------------------------------------------
    def _group_identifier(self, group):
        if not group:
            return False
        return getattr(group, "atpm_external_id", False) or group.id

    def _product_template_identifier(self, template):
        if not template:
            return False
        return getattr(template, "atpm_id", False) or template.id

    def _product_identifier(self, product):
        if not product:
            return False
        return getattr(product, "atpm_id", False) or product.id

    def _component_identifier(self, component):
        if not component:
            return False
        return getattr(component, "atpm_external_id", False) or component.id

    def _partner_identifier(self, partner):
        if not partner:
            return False
        return partner.vat or partner.email or partner.id

    def _sale_identifier(self, sale):
        if not sale:
            return False
        return (
            getattr(sale, "x_external_id", False)
            or sale.display_name
            or sale.name
            or False
        )


class WarrantyClaimRequest(models.Model):
    _inherit = "warranty.claim.request"

    x_external_reference = fields.Char(
        string="Claim Reference",
        help="External identifier shared with ATPM.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if self.env.context.get("skip_warranty_sync"):
            return records
        for record in records:
            warranty = record.warranty_id
            if warranty:
                warranty._enqueue_sync_job()
        return records

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("skip_warranty_sync"):
            return res
        warranties = self.mapped("warranty_id")
        if warranties:
            warranties._enqueue_sync_job()
        return res
