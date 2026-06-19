# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.addons.ics_dms_flags_ee_build.models.mixin import DmsOutboundMixin
import logging
_logger = logging.getLogger(__name__)

class AccountAccount(models.Model):
    _inherit = ["account.account", "dms.outbound.mixin"]
    _name = "account.account"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/coa/upsert"
    _dms_fields_watch = (
        "name", "code", 
        "user_type_id", "currency_id", "active", "ics_dms_integration"
    )

    def _dms_build_payload(self):
        self.ensure_one()

        if not self.code:
            _logger.info(
                "[DMS COA] Skipping outbound for company %s (empty code) record ID %s",
                self.env.company.name,
                self.id
            )
            return None

        payload = {
            "external_id": f"coa:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,

            "name": self.name,
            "code": self.code,

            "x_name": self.name,
            "x_code": self.code,

            "reconcile": self.reconcile,
            "deprecated": self.deprecated,
            "note": self.note or "",

            "account_type": self.account_type,
            "internal_group": self.internal_group,
            "include_initial_balance": getattr(self, "include_initial_balance", False),
            "root_id": self.root_id.id if hasattr(self, "root_id") and self.root_id else None,
            "currency_id": self.currency_id.id if self.currency_id else None,
            "group_id": self.group_id.id if self.group_id else None,

            "tag_ids": self.tag_ids.ids if self.tag_ids else [],
            "tax_ids": self.tax_ids.ids if hasattr(self, "tax_ids") and self.tax_ids else [],
            "allowed_journal_ids": self.allowed_journal_ids.ids if hasattr(self, "allowed_journal_ids") else [],

            "display_name": self.display_name,
            "create_date": self.create_date.isoformat() if self.create_date else None,
            "write_date": self.write_date.isoformat() if self.write_date else None,
        }

        for field_name, field in self._fields.items():
            if field_name.startswith("x_"):
                try:
                    value = getattr(self, field_name)
                    if isinstance(value, models.BaseModel):
                        payload[field_name] = value.id
                    elif isinstance(value, list):
                        payload[field_name] = [v.id for v in value]
                    else:
                        payload[field_name] = value
                except Exception:
                    _logger.debug(f"Skipping custom field {field_name} for payload")

        return payload

class AccountTax(models.Model):
    _inherit = ["account.tax", "dms.outbound.mixin"]
    _name = "account.tax"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/tax/upsert"
    _dms_fields_watch = (
        "name", "amount", "amount_type", "type_tax_use", 
        "company_id", "active", "ics_dms_integration", "invoice_label"
    )

    def _dms_build_payload(self):
        self.ensure_one()

        def _serialize_repartition_lines(lines):
            res = []
            for line in lines:
                res.append({
                    "factor_percent": line.factor_percent or 0.0,
                    "account_external_id": f"coa:{self.env.cr.dbname}:{line.account_id.id}"
                        if line.account_id else None,
                    "tag_external_ids": [
                        f"tag:{self.env.cr.dbname}:{t.id}" for t in line.tag_ids
                    ] if line.tag_ids else []
                })
            return res

        return {
            "external_id": f"tax:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "amount": self.amount,
            "amount_type": self.amount_type,
            "type_tax_use": self.type_tax_use,
            "tax_scope": self.tax_scope,
            "description": self.description,
            "country_id": self.country_id.id,
            "active": bool(self.active),
            "invoice_label": self.invoice_label,
            "invoice_repartition_lines": _serialize_repartition_lines(self.invoice_repartition_line_ids),
            "refund_repartition_lines": _serialize_repartition_lines(self.refund_repartition_line_ids),
        }

class AccountJournal(models.Model):
    _inherit = ["account.journal", "dms.outbound.mixin"]
    _name = "account.journal"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/journal/upsert"
    _dms_fields_watch = (
        "name", "code", "type", "company_id", "currency_id", 
        "active", "ics_dms_integration", "inbound_payment_method_line_ids", "outbound_payment_method_line_ids"
    )

    def _dms_build_payload(self):
        self.ensure_one()

        def _build_payment_lines(lines):
            """Helper to build payment line payload with COA sync."""
            result = []
            for line in lines:
                method = line.payment_method_id
                journal = line.journal_id
                coa_id = line.payment_account_id or journal.default_account_id
                result.append({
                    "line_id": line.id,
                    "name": method.name if method else "",
                    "code": method.code if method else "",
                    "payment_type": method.payment_type if method else "",
                    "company_id": journal.company_id.id if journal.company_id else None,
                    "account_external_id": (
                        f"coa:{self.env.cr.dbname}:{coa_id.id}" if coa_id else None
                    ),
                })
            return result

        def _format_coa(coa):
            """Helper to safely return COA external id string."""
            return f"coa:{self.env.cr.dbname}:{coa.id}" if coa else None

        return {
            "external_id": f"journal:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "code": self.code,
            "type": self.type, 
            "company_id": self.company_id.id if self.company_id else None,
            "currency": self.currency_id.name if self.currency_id else None,
            "active": bool(self.active),

            "default_account_external_id": _format_coa(self.default_account_id),
            "suspense_account_external_id": _format_coa(self.suspense_account_id),
            "profit_account_external_id": _format_coa(self.profit_account_id),
            "loss_account_external_id": _format_coa(self.loss_account_id),

            "incoming_payment_lines": _build_payment_lines(self.inbound_payment_method_line_ids),
            "outgoing_payment_lines": _build_payment_lines(self.outbound_payment_method_line_ids),
        }

class ProductCategory(models.Model):
    _inherit = ["product.category", "dms.outbound.mixin"]
    _name = "product.category"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/product_category/upsert"
    _dms_fields_watch = (
        "name",
        "parent_id",
        "property_cost_method",
        "property_valuation",
        "property_account_downpayment_categ_id",
        "property_stock_valuation_account_id",
        "property_stock_account_input_categ_id",
        "property_stock_account_output_categ_id",
        "property_stock_journal",
        "property_account_income_categ_id",
        "property_account_expense_categ_id",
        "ics_dms_integration",
        "commercial_category",
    )

    def _dms_build_payload(self):
        self.ensure_one()

        payload = {
            "external_id": f"pcat:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "parent_external_id": (
                f"pcat:{self.env.cr.dbname}:{self.parent_id.id}"
                if self.parent_id else None
            ),
            "property_cost_method": self.property_cost_method or None,
            "property_valuation": self.property_valuation or None,
            "commercial_category": self.commercial_category or None,

            "downpayment_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_account_downpayment_categ_id.id}"
                if self.property_account_downpayment_categ_id else None
            ),

            "stock_valuation_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_stock_valuation_account_id.id}"
                if self.property_stock_valuation_account_id else None
            ),
            "stock_input_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_stock_account_input_categ_id.id}"
                if self.property_stock_account_input_categ_id else None
            ),
            "stock_output_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_stock_account_output_categ_id.id}"
                if self.property_stock_account_output_categ_id else None
            ),

            "stock_journal_external_id": (
                f"journal:{self.env.cr.dbname}:{self.property_stock_journal.id}"
                if self.property_stock_journal else None
            ),

            "income_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_account_income_categ_id.id}"
                if self.property_account_income_categ_id else None
            ),
            "expense_account_external_id": (
                f"coa:{self.env.cr.dbname}:{self.property_account_expense_categ_id.id}"
                if self.property_account_expense_categ_id else None
            ),
        }

        return payload

class ProductAttribute(models.Model):
    _inherit = ["product.attribute", "dms.outbound.mixin"]
    _name = "product.attribute"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/product_attribute/upsert"
    _dms_fields_watch = ("name", "display_type", "create_variant", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"pattr:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "display_type": getattr(self, "display_type", None),
            "create_variant": getattr(self, "create_variant", None),
            "active": bool(self.active),
        }

class UoMCategory(models.Model):
    _inherit = ["uom.category", "dms.outbound.mixin"]
    _name = "uom.category"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/uom_category/upsert"
    _dms_fields_watch = ("name", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"uomcat:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
        }

class UoM(models.Model):
    _inherit = ["uom.uom", "dms.outbound.mixin"]
    _name = "uom.uom"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/uom/upsert"
    _dms_fields_watch = ("name", "category_id", "uom_type", "factor", "rounding", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"uom:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "category_external_id": f"uomcat:{self.env.cr.dbname}:{self.category_id.id}" if self.category_id else None,
            "uom_type": self.uom_type,  
            "factor": self.factor,
            "rounding": self.rounding,
        }


class ProductTemplate(models.Model):
    _inherit = ["product.template", "dms.outbound.mixin"]
    _name = "product.template"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/product_template/upsert"
    _dms_fields_watch = (
        "name",
        "categ_id",
        "uom_id",
        "uom_po_id",
        "list_price",
        "type",
        "active",
        "ics_dms_integration",
        "standard_price",
        "is_storable",
        "invoicing_policy", 
        "invoicing_policy", 
        "taxes_id", 
        "supplier_taxes_id", 
    )

    def _dms_build_payload(self):
        self.ensure_one()

        def _serialize_pack_products(lines):
            result = []
            for line in lines:
                if not line.product_id:
                    continue
                result.append({
                    "component_external_id": f"prod:{self.env.cr.dbname}:{line.product_id.id}",
                    "quantity": line.quantity or 1.0,
                    "price": line.price or 0.0,
                })
            return result

        def _serialize_taxes(taxes):
            return [
                {
                    "tax_external_id": f"tax:{self.env.cr.dbname}:{t.id}",
                    "tax_name": t.name,
                    "tax_amount": t.amount,
                    "tax_type": t.amount_type,
                    "tax_use": t.type_tax_use,
                }
                for t in taxes
            ] if taxes else []

        payload = {
            "external_id": f"ptmpl:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "default_code": self.default_code,
            "category_external_id": (
                f"pcat:{self.env.cr.dbname}:{self.categ_id.id}"
                if self.categ_id
                else None
            ),
            "uom_external_id": (
                f"uom:{self.env.cr.dbname}:{self.uom_id.id}"
                if self.uom_id
                else None
            ),
            "uom_po_external_id": (
                f"uom:{self.env.cr.dbname}:{self.uom_po_id.id}"
                if self.uom_po_id
                else None
            ),
            "list_price": self.list_price or 0.0,
            "standard_price": self.standard_price or 0.0,
            "is_storable": self.is_storable,
            "type": self.type or "",
            "commercial_category": self.commercial_category or None,
            "is_pack": self.is_pack or False,
            "lot_valuated": self.lot_valuated,
            "create_repair": self.create_repair,
            "track_inventory": bool(self.tracking and self.tracking != "none"),
            "morena": self.tracking,
            "track_inventory_mode": self.tracking,
            "invoice_policy": self.invoice_policy or "",
            "pack_lines": _serialize_pack_products(self.pack_products_ids),
            "product_external_id": f"prod:{self.env.cr.dbname}:{self.product_variant_id.id}",
            "product_atpm_id": self.product_variant_id.id,

            "customer_taxes": _serialize_taxes(self.taxes_id),
            "vendor_taxes": _serialize_taxes(self.supplier_taxes_id),

            "barcode": self.product_variant_id.barcode,
        }

        return payload

class ProductProduct(models.Model):
    _inherit = ["product.product", "dms.outbound.mixin"]
    _name = "product.product"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/product/upsert"
    _dms_fields_watch = ("name", "default_code", "product_tmpl_id", "barcode", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"prod:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.display_name or self.name,
            "default_code": self.default_code or None,
            "barcode": self.barcode or None,
            "template_external_id": f"ptmpl:{self.env.cr.dbname}:{self.product_tmpl_id.id}" if self.product_tmpl_id else None,
        }
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals.setdefault("ics_dms_integration", True)

        recs = super().create(vals_list)
        return recs
    
class WarrantyGroup(models.Model):
    _inherit = ["warranty.group", "dms.outbound.mixin"]
    _name = "warranty.group"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/warranty_group/upsert"
    _dms_fields_watch = ("name", "category", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()

        components_data = []
        for comp in self.component_ids:
            components_data.append({
                "external_id": f"wcomp:{self.env.cr.dbname}:{comp.id}",
                "atpm_id": comp.id,
                "name": comp.name,
                "odometer_km": comp.odometer_km,
            })

        return {
            "external_id": f"wgrp:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "category": self.category or None,  
            "components": components_data,      
        }

class WarrantyComponent(models.Model):
    _inherit = ["warranty.component", "dms.outbound.mixin"]
    _name = "warranty.component"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/warranty_component/upsert"
    _dms_fields_watch = ("name", "warranty_group_id", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"wcomp:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "odometer_km": self.odometer_km,
            "group_external_id": f"wgrp:{self.env.cr.dbname}:{self.warranty_group_id.id}" if getattr(self, "warranty_group_id", False) else None,
        }

class ResPartnerCategory(models.Model):
    _inherit = ["res.partner.category", "dms.outbound.mixin"]
    _name = "res.partner.category"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/partner_category/upsert"
    _dms_fields_watch = ("name", "parent_id", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"pcatg:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "parent_external_id": f"pcatg:{self.env.cr.dbname}:{self.parent_id.id}" if self.parent_id else None,
        }

class ResPartner(models.Model):
    _inherit = ["res.partner", "dms.outbound.mixin"]
    _name = "res.partner"
    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/partner/upsert"
    _dms_fields_watch = ("name", "email", "phone", "vat", "is_company", "company_type", "parent_id", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        self.ensure_one()
        return {
            "external_id": f"partner:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "email": self.email or None,
            "phone": self.phone or None,
            "vat": self.vat or None,
            "is_company": bool(self.is_company),
            "company_type": self.company_type or None,
            "parent_external_id": f"partner:{self.env.cr.dbname}:{self.parent_id.id}" if self.parent_id else None,
            "street2": self.street2,
            "website": self.website,
            "state_id": self.state_id.id,
            "l10n_id_pkp": self.l10n_id_pkp,
        }


class ProductAttributeValue(models.Model):
    _inherit = ["product.attribute.value", "dms.outbound.mixin"]
    _name = "product.attribute.value"

    ics_dms_integration = fields.Boolean(string="DMS Integration")

    _dms_endpoint_upsert = "/ics/dms/v1/product_attribute_value/upsert"
    _dms_fields_watch = ("name", "attribute_id", "sequence", "is_custom", "active", "ics_dms_integration")

    def _dms_build_payload(self):
        """Build payload for each Product Attribute Value."""
        self.ensure_one()
        return {
            "external_id": f"pattrval:{self.env.cr.dbname}:{self.id}",
            "atpm_id": self.id,
            "name": self.name,
            "attribute_external_id": f"pattr:{self.env.cr.dbname}:{self.attribute_id.id}"
                if self.attribute_id else None,
            "sequence": self.sequence,
            "is_custom": getattr(self, "is_custom", False),
        }
