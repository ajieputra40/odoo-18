# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _name = 'product.template'
    _inherit = ['product.template', 'ics.warranty.master.sync.mixin']

    _dms_endpoint_upsert = "/ics/dms/v1/product_template/upsert"
    _dms_fields_watch = (
        "warranty_available",
        "warranty_group_id",
        "ics_dms_integration",
    )
    _dms_watch_fields = _dms_fields_watch
    _dms_sync_watch_fields = (
        "name",
        "warranty_available",
        "warranty_group_id",
        "ics_dms_integration",
        "dms_sync_enabled",
        "active",
        "product_variant_ids",
    )

    warranty_available = fields.Boolean(
        string=_('Warranty Available'),
        help=_('Enable to allow this product to be sold with warranty.'),
    )
    warranty_group_id = fields.Many2one(
        'warranty.group',
        string=_('Warranty Group')
    )
    ics_dms_integration = fields.Boolean()

    dms_sync_enabled = fields.Boolean(
        string=_('DMS Integration'),
        related='ics_dms_integration',
        store=True,
        readonly=False,
    )

    @api.onchange('warranty_available')
    def _onchange_warranty_available(self):
        if not self.warranty_available:
            self.warranty_group_id = False

    @api.constrains('warranty_available', 'warranty_group_id')
    def _check_warranty_fields(self):
        for rec in self:
            if rec.warranty_available and not rec.warranty_group_id:
                raise ValidationError(_('Warranty Group is required when Warranty Available is enabled.'))

    # ------------------------------------------------------------------
    # DMS outbound helpers
    # ------------------------------------------------------------------
    def _dms_build_payload(self):
        self.ensure_one()
        base_payload = {}
        try:
            base_payload = super()._dms_build_payload()
        except NotImplementedError:
            base_payload = {}
        except AttributeError:
            base_payload = {}

        if not isinstance(base_payload, dict):
            base_payload = {}

        warranty_payload = {
            "external_id": base_payload.get("external_id") or f"ptmpl:{self.env.cr.dbname}:{self.id}",
            "atpm_id": base_payload.get("atpm_id") or self.id,
            "warranty_available": bool(self.warranty_available),
            "warranty_group_id": self.warranty_group_id.id if self.warranty_group_id else False,
            "warranty_group_external_id": (
                self.warranty_group_id
                and f"wgrp:{self.env.cr.dbname}:{self.warranty_group_id.id}"
                or False
            ),
        }

        base_payload.update(warranty_payload)
        return base_payload

    # ------------------------------------------------------------------
    # Warranty master outbound helpers
    # ------------------------------------------------------------------
    def _dms_master_payload(self, dealer_meta):
        records = [rec._dms_master_product_payload(dealer_meta) for rec in self]
        return {"products": records} if records else {}

    def _dms_master_product_payload(self, dealer_meta):
        self.ensure_one()
        payload = self._dms_build_payload() or {}
        if not isinstance(payload, dict):
            payload = {}

        payload.setdefault("external_id", self._dms_make_external_id("ptmpl", self.id))
        payload.setdefault("atpm_id", self.id)
        payload["name"] = self.display_name or self.name or ""
        payload["active"] = bool(getattr(self, "active", True))
        payload["warranty_available"] = bool(self.warranty_available)
        payload["warranty_group_id"] = self.warranty_group_id.id if self.warranty_group_id else False
        payload["warranty_group_external_id"] = (
            self._dms_make_external_id("wgrp", self.warranty_group_id.id)
            if self.warranty_group_id
            else False
        )

        if self.warranty_group_id:
            payload["warranty_group_name"] = self.warranty_group_id.name or ""

        variants = []
        for variant in self.product_variant_ids:
            variants.append({
                "external_id": self._dms_make_external_id("prod", variant.id),
                "atpm_id": variant.id,
                "name": variant.display_name or variant.name or "",
                "default_code": variant.default_code or None,
                "barcode": variant.barcode or None,
                "active": bool(getattr(variant, "active", True)),
            })
        if variants:
            payload["variants"] = variants

        if dealer_meta.get("dealer_ids"):
            payload["dealer_ids"] = dealer_meta["dealer_ids"]
        if dealer_meta.get("dealer_external_ids"):
            payload["dealer_external_ids"] = dealer_meta["dealer_external_ids"]

        return payload
