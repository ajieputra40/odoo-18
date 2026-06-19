# -*- coding: utf-8 -*-
import json
import logging
import re

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class DMSWarranty(models.Model):
    _name = "dms.warranty"
    _description = "DMS Warranty"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(string="Warranty No.", required=True,
                       tracking=True, readonly=True)
    partner_id = fields.Many2one(
        "res.partner", string="Customer", readonly=True)
    product_tmpl_id = fields.Many2one(
        "product.template", string="Product", readonly=True)
    product_id = fields.Many2one(
        "product.product", string="Variant", readonly=True)
    dms_id = fields.Char(string="DMS ID", index=True, readonly=True)
    group_id = fields.Many2one(
        "warranty.group", string="Warranty Group", readonly=True)
    lot_reference = fields.Char(string="Lot/Serial Reference", readonly=True)
    sale_reference = fields.Char(string="Sale Order Reference", readonly=True)
    start_date = fields.Date("Start Date", readonly=True)
    end_date = fields.Date("End Date", readonly=True)
    company_id = fields.Many2one(
        "res.company", string="Company", readonly=True)
    dealer_company_id = fields.Many2one(
        "dms.dealer.company", string="Dealer Company", readonly=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("in_progress", "In Progress"),
            ("done", "Done"),
            ("cancel", "Cancelled"),
            ("claim", "Claim"),
            ("expired", "Expired"),
        ],
        default="draft",
        string="Status",
        tracking=True,
        readonly=True,
    )
    duration_months = fields.Integer(string="Duration (Months)", readonly=True)
    serial_number = fields.Char(string="Serial Number", readonly=True)
    dinamo_number = fields.Char(string="Dinamo Number", readonly=True)
    delivery_ref = fields.Char(string="Delivery Reference", readonly=True)
    claim_reference = fields.Char(string="Claim Reference", readonly=True)
    warranty_type = fields.Char(string="Warranty Type", readonly=True)
    start_km = fields.Float("Start KM/Odometer", readonly=True)
    end_km = fields.Float("End KM/Odometer", readonly=True)
    vehicle_vin = fields.Char("VIN/Chassis No.", readonly=True)
    vehicle_plate = fields.Char("License Plate", readonly=True)
    component_line_ids = fields.One2many(
        "dms.warranty.claim",
        "warranty_id",
        string="Warranty Claims",
        readonly=True,
    )
    claim_ids = fields.One2many(
        "dms.warranty.claim",
        "warranty_id",
        string="Claims",
        readonly=True,
    )
    claim_count = fields.Integer(
        string="Claim Count", compute="_compute_claim_count", readonly=True)
    note = fields.Text("Notes", readonly=True)
    payload_snapshot = fields.Text(
        string="Last Payload Snapshot", readonly=True)
    atpm_registered = fields.Boolean("ATPM Registered")
    dms_id_registered = fields.Boolean("DMS ID Registered")

    @api.depends("component_line_ids")
    def _compute_claim_count(self):
        for rec in self:
            rec.claim_count = len(rec.component_line_ids)

    # ------------------------------------------------------------------
    # API entry point
    # ------------------------------------------------------------------
    @api.model
    def upsert_from_payload(self, payload):
        if not isinstance(payload, dict):
            raise ValidationError(_("Payload must be a JSON object."))

        warranty_block = payload.get("warranty") or {}
        if not warranty_block:
            raise ValidationError(_("Payload missing warranty information."))

        claims_block = payload.get("claims") or []

        partner = self._resolve_partner(warranty_block.get("partner") or {})
        company = self._resolve_company(
            warranty_block.get("company_id"),
            warranty_block.get("company") or {},
        )
        group = self._resolve_group(
            warranty_block.get("group_id"),
            warranty_block.get("group") or {},
        )
        product_template = self._resolve_product_template(
            warranty_block.get("product_tmpl_id"),
            warranty_block.get("product_template") or {},
        )
        product = self._resolve_product(
            warranty_block.get("product_id"),
            warranty_block.get("product") or {},
            product_template,
        )
        lot = self._resolve_lot(
            warranty_block.get("lot_id"),
            warranty_block.get("lot") or {},
            product,
        )
        sale_reference = (
            (warranty_block.get("sale") or {}).get("external_id")
            or (warranty_block.get("sale") or {}).get("name")
            or warranty_block.get("sale_id")
        )
        lot_reference = (
            warranty_block.get("lot_id")
            or (warranty_block.get("lot") or {}).get("name")
            or (lot.name if lot else False)
            or warranty_block.get("serial_number")
        )
        dealer_company = self._resolve_dealer(
            company, warranty_block.get("dealer") or {})

        vals = {
            "name": warranty_block.get("name"),
            "state": warranty_block.get("state") or "draft",
            "dms_id": warranty_block.get("dms_id") or str(warranty_block.get("delivery_ref") or "") or False,
            "group_id": group.id if group else False,
            "product_tmpl_id": product_template.id if product_template else False,
            "product_id": product.id if product else False,
            "partner_id": partner.id if partner else False,
            "sale_reference": sale_reference or False,
            "company_id": company.id if company else False,
            "dealer_company_id": dealer_company.id if dealer_company else False,
            "start_date": warranty_block.get("start_date"),
            "end_date": warranty_block.get("end_date"),
            "duration_months": self._int_or_zero(warranty_block.get("duration_months")),
            "serial_number": warranty_block.get("serial_number") or lot_reference,
            "lot_reference": lot_reference or False,
            "dinamo_number": warranty_block.get("dinamo_number") or getattr(lot, "x_dinamo_number", False),
            "delivery_ref": warranty_block.get("delivery_ref"),
            "claim_reference": warranty_block.get("claim_reference"),
            "payload_snapshot": json.dumps(payload, sort_keys=True, default=str),
        }

        existing = self._find_existing_record(warranty_block)
        if existing:
            existing.write(vals)
            record = existing
            _logger.info("Updated DMS warranty %s from payload", record.id)
        else:
            record = self.create(vals)
            _logger.info("Created DMS warranty %s from payload", record.id)

        record._sync_claims(claims_block)

        self.env["ir.logging"].sudo().create(
            {
                "name": "warranty_new",
                "type": "server",
                "dbname": self.env.cr.dbname,
                "level": "INFO",
                "message": f"Warranty payload ingested for {record.id}",
                "path": __name__,
                "func": "upsert_from_payload",
                "line": 0,
            }
        )
        return record

    def _sync_claims(self, claim_payloads):
        self.ensure_one()
        Claim = self.env["dms.warranty.claim"].sudo()
        self.component_line_ids.unlink()

        for claim_payload in claim_payloads:
            claim_vals, line_payloads = self._prepare_claim_vals(claim_payload)
            if not claim_vals:
                continue
            claim_vals["warranty_id"] = self.id
            claim_vals["line_ids"] = [
                (0, 0, line_vals)
                for line_vals in map(self._prepare_claim_line_vals, line_payloads)
                if line_vals
            ]
            Claim.create(claim_vals)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _int_or_zero(self, value):
        if value in (None, ""):
            return 0
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    def _find_existing_record(self, warranty_block):
        domain = []
        delivery_ref = warranty_block.get("delivery_ref")
        name = warranty_block.get("name")
        dms_id = warranty_block.get("dms_id")
        serial = warranty_block.get("serial_number")

        if dms_id:
            domain.append(("dms_id", "=", dms_id))
        if delivery_ref:
            domain.append(("delivery_ref", "=", str(delivery_ref)))
        if name:
            domain.append(("name", "=", name))

        record = self.browse()
        if domain:
            if len(domain) > 1:
                domain = ["|"] * (len(domain) - 1) + domain
            record = self.search(domain, limit=1)
        if not record and serial:
            record = self.search([("serial_number", "=", serial)], limit=1)
        return record

    def _resolve_partner(self, partner_payload):
        Partner = self.env["res.partner"].sudo()
        if not partner_payload:
            return Partner.browse()

        vat = partner_payload.get("vat")
        email = partner_payload.get("email")
        phone = partner_payload.get("phone") or partner_payload.get("mobile")
        name = partner_payload.get("name")

        domain = []
        if vat:
            domain = [("vat", "=", vat)]
        elif email:
            domain = [("email", "=", email)]
        elif phone:
            domain = ["|", ("phone", "=", phone), ("mobile", "=", phone)]
        elif name:
            domain = [("name", "=", name)]

        partner = domain and Partner.search(
            domain, limit=1) or Partner.browse()
        if not partner:
            partner_vals = {
                "name": name or _("Warranty Customer"),
                "vat": vat,
                "email": email,
                "phone": partner_payload.get("phone"),
                "mobile": partner_payload.get("mobile"),
                "street": partner_payload.get("street"),
                "street2": partner_payload.get("street2"),
                "city": partner_payload.get("city"),
                "zip": partner_payload.get("zip"),
                "company_type": "person",
            }
            country_code = partner_payload.get("country_code")
            if country_code:
                Country = self.env["res.country"].sudo()
                country = Country.search(
                    [("code", "=", country_code)], limit=1)
                if country:
                    partner_vals["country_id"] = country.id
            partner = Partner.create(partner_vals)
        return partner

    def _resolve_company(self, company_id, company_payload):
        Company = self.env["res.company"].sudo()
        if company_id:
            company = Company.browse(company_id)
            if company and company.exists():
                return company
        name = company_payload.get("name")
        if name:
            company = Company.search([("name", "=", name)], limit=1)
            if company:
                return company
        return self.env.company

    def _resolve_product_template(self, identifier, template_payload):
        Template = self.env["product.template"].sudo()
        candidate = Template.browse()
        if identifier:
            try:
                candidate = Template.browse(int(identifier))
                if candidate and candidate.exists():
                    return candidate
            except (TypeError, ValueError):
                candidate = Template.search(
                    [("atpm_id", "=", identifier)], limit=1
                ) if "atpm_id" in Template._fields else Template.browse()
                if candidate:
                    return candidate
        atpm_id = template_payload.get("atpm_id")
        if atpm_id and "atpm_id" in Template._fields:
            candidate = Template.search([("atpm_id", "=", atpm_id)], limit=1)
            if candidate:
                return candidate
        name = template_payload.get("name")
        if name:
            candidate = Template.search([("name", "=", name)], limit=1)
        return candidate

    def _resolve_product(self, identifier, product_payload, template=None):
        Product = self.env["product.product"].sudo()
        candidate = Product.browse()
        if identifier:
            try:
                candidate = Product.browse(int(identifier))
                if candidate and candidate.exists():
                    return candidate
            except (TypeError, ValueError):
                candidate = Product.search(
                    [("atpm_id", "=", identifier)], limit=1
                ) if "atpm_id" in Product._fields else Product.browse()
                if candidate:
                    return candidate
        atpm_id = product_payload.get("atpm_id")
        if atpm_id and "atpm_id" in Product._fields:
            candidate = Product.search([("atpm_id", "=", atpm_id)], limit=1)
            if candidate:
                return candidate
        default_code = product_payload.get("default_code")
        if default_code:
            candidate = Product.search(
                [("default_code", "=", default_code)], limit=1)
            if candidate:
                return candidate
        if template and template.product_variant_id:
            return template.product_variant_id
        return candidate

    def _resolve_lot(self, identifier, lot_payload, product):
        Lot = self.env["stock.lot"].sudo()
        name = identifier or lot_payload.get(
            "name") or lot_payload.get("display_name")
        if not name:
            return Lot.browse()
        domain = [("name", "=", name)]
        if product and product.exists():
            domain.append(("product_id", "=", product.id))
        lot = Lot.search(domain, limit=1)
        if not lot and product and product.exists():
            lot = Lot.create(
                {
                    "name": name,
                    "product_id": product.id,
                    "company_id": self.env.company.id,
                }
            )
        if lot and lot_payload.get("dinamo_number") and hasattr(lot, "x_dinamo_number"):
            lot.sudo().write(
                {"x_dinamo_number": lot_payload.get("dinamo_number")})
        return lot

    def _resolve_sale(self, identifier, sale_payload):
        Sale = self.env["sale.order"].sudo()
        if identifier:
            try:
                sale = Sale.browse(int(identifier))
                if sale and sale.exists():
                    return sale
            except (TypeError, ValueError):
                pass
            sale = Sale.search([("x_external_id", "=", identifier)], limit=1)
            if sale:
                return sale
            sale = Sale.search([("name", "=", identifier)], limit=1)
            if sale:
                return sale
        external = sale_payload.get("external_id")
        if external:
            sale = Sale.search([("x_external_id", "=", external)], limit=1)
            if sale:
                return sale
        name = sale_payload.get("name") or sale_payload.get("display_name")
        if name:
            sale = Sale.search([("name", "=", name)], limit=1)
            if sale:
                return sale
        return Sale.browse()

    def _parse_external_id(self, value):
        """
        Return int(id) if value contains a numeric id (either '1' or '...:1').
        Otherwise return None.
        """
        if value is None:
            return None
        # If it's already an int-like string, accept it
        try:
            return int(value)
        except (TypeError, ValueError):
            pass
        # Otherwise try to extract trailing digits
        try:
            s = str(value)
        except Exception:
            return None
        m = re.search(r"(\d+)$", s)
        if m:
            try:
                return int(m.group(1))
            except (TypeError, ValueError):
                return None
        return None

    def _resolve_group(self, identifier, group_payload):
        Group = self.env["warranty.group"].sudo()
        # 1) identifier param (explicit id or id-like)
        if identifier:
            parsed = self._parse_external_id(identifier)
            if parsed:
                group = Group.browse(parsed)
                if group and group.exists():
                    return group
            # fallback: when identifier is a name or external key
            group = Group.search([("name", "=", identifier)], limit=1)
            if group:
                return group

        # 2) group_payload.atpm_external_id or similar
        external = group_payload.get(
            "atpm_external_id") or group_payload.get("external_id")
        if external:
            parsed = self._parse_external_id(external)
            if parsed:
                group = Group.browse(parsed)
                if group and group.exists():
                    return group
            # fallback: search by external-id field if present
            if "atpm_external_id" in Group._fields:
                group = Group.search(
                    [("atpm_external_id", "=", external)], limit=1)
                if group:
                    return group
            if "external_id" in Group._fields:
                group = Group.search([("external_id", "=", external)], limit=1)
                if group:
                    return group
            # last resort: maybe payload gave name inside external
            group = Group.search([("name", "=", external)], limit=1)
            if group:
                return group

        # 3) name in payload
        name = group_payload.get("name")
        if name:
            group = Group.search([("name", "=", name)], limit=1)
            if group:
                return group

        return Group.browse()

    def _resolve_component(self, identifier, component_payload):
        Component = self.env["warranty.component"].sudo()
        # 1) identifier param
        if identifier:
            parsed = self._parse_external_id(identifier)
            if parsed:
                comp = Component.browse(parsed)
                if comp and comp.exists():
                    return comp
            comp = Component.search([("name", "=", identifier)], limit=1)
            if comp:
                return comp

        # 2) external id in payload
        external = component_payload.get(
            "external_id") or component_payload.get("atpm_external_id")
        if external:
            parsed = self._parse_external_id(external)
            if parsed:
                comp = Component.browse(parsed)
                if comp and comp.exists():
                    return comp
            # try common external fields
            if "external_id" in Component._fields:
                comp = Component.search(
                    [("external_id", "=", external)], limit=1)
                if comp:
                    return comp
            if "atpm_external_id" in Component._fields:
                comp = Component.search(
                    [("atpm_external_id", "=", external)], limit=1)
                if comp:
                    return comp
            comp = Component.search([("name", "=", external)], limit=1)
            if comp:
                return comp

        # 3) name
        name = component_payload.get("name")
        if name:
            comp = Component.search([("name", "=", name)], limit=1)
            if comp:
                return comp

        return Component.browse()

    def _resolve_dealer(self, company, dealer_payload):
        Dealer = self.env["dms.dealer.company"].sudo()
        if not dealer_payload:
            return Dealer.browse()
        atpm_id = dealer_payload.get("atpm_id")
        name = dealer_payload.get("name") or (company and company.name)
        if atpm_id:
            dealer = Dealer.search(
                [
                    ("id", "=", atpm_id),
                ],
                limit=1,
            )
            if dealer:
                return dealer
        if name:
            dealer = Dealer.search([("name", "=", name)], limit=1)
            if dealer:
                return dealer
        return Dealer.browse()

    def _resolve_currency(self, currency_id, currency_code):
        Currency = self.env["res.currency"].sudo()
        if currency_id:
            currency = Currency.browse(currency_id)
            if currency and currency.exists():
                return currency
        if currency_code:
            currency = Currency.search(
                ["|", ("name", "=", currency_code), ("symbol", "=", currency_code)], limit=1)
            if currency:
                return currency
        return self.env.company.currency_id

    def _prepare_claim_vals(self, claim_payload):
        if not isinstance(claim_payload, dict):
            return False, []

        partner = self._resolve_partner(claim_payload.get("partner") or {})
        component = self._resolve_component(
            claim_payload.get("component_id"),
            claim_payload.get("component") or {},
        )
        product_template = self._resolve_product_template(
            claim_payload.get("product_tmpl_id"),
            claim_payload.get("product_template") or {},
        )
        product = self._resolve_product(
            claim_payload.get("product_id"),
            claim_payload.get("product") or {},
            product_template,
        )
        lot = self._resolve_lot(
            claim_payload.get("lot_id"),
            claim_payload.get("lot") or {},
            product,
        )
        lot_reference = (
            claim_payload.get("lot_id")
            or (claim_payload.get("lot") or {}).get("name")
            or (claim_payload.get("lot") or {}).get("display_name")
            or (lot.display_name if lot else False)
            or (lot.name if lot else False)
        )
        company = self._resolve_company(
            claim_payload.get("company_id"),
            claim_payload.get("company") or {},
        )
        repair = self._resolve_repair(
            claim_payload.get("repair_id"),
            claim_payload.get("repair") or {},
        )

        vals = {
            "name": claim_payload.get("name"),
            "state": claim_payload.get("state") or "draft",
            "partner_id": partner.id if partner else False,
            "component_id": component.id if component else False,
            "odometer_km": self._int_or_zero(claim_payload.get("odometer_km")),
            "duration_months": self._int_or_zero(claim_payload.get("duration_months")),
            "start_date": claim_payload.get("start_date"),
            "end_date": claim_payload.get("end_date"),
            "group_id": component.group_ids[:1].id if component and component.group_ids else False,
            "product_tmpl_id": product_template.id if product_template else False,
            "product_id": product.id if product else False,
            "lot_reference": lot_reference or False,
            "company_id": company.id if company else False,
            "repair_id": repair.id if repair else False,
            "x_external_reference": claim_payload.get("x_external_reference"),
        }
        return vals, claim_payload.get("line_ids") or []

    def _prepare_claim_line_vals(self, line_payload):
        if not isinstance(line_payload, dict):
            return False
        product = self._resolve_product(
            line_payload.get("product_id"),
            line_payload.get("product") or {},
            None,
        )
        currency = self._resolve_currency(
            line_payload.get("currency_id"),
            line_payload.get("currency"),
        )
        price = line_payload.get("price") or 0.0
        try:
            price = float(price)
        except (TypeError, ValueError):
            price = 0.0
        quantity = line_payload.get("quantity") or 0.0
        try:
            quantity = float(quantity)
        except (TypeError, ValueError):
            quantity = 0.0
        return {
            "product_id": product.id if product else False,
            "quantity": quantity,
            "price": price,
            "currency_id": currency.id if currency else False,
        }

    def _resolve_repair(self, identifier, repair_payload):
        Repair = self.env["repair.order"].sudo()
        if identifier:
            try:
                repair = Repair.browse(int(identifier))
                if repair and repair.exists():
                    return repair
            except (TypeError, ValueError):
                pass
            repair = Repair.search([("name", "=", identifier)], limit=1)
            if repair:
                return repair
        name = repair_payload.get("name")
        if name:
            repair = Repair.search([("name", "=", name)], limit=1)
            if repair:
                return repair
        return Repair.browse()
