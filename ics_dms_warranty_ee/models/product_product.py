# -*- coding: utf-8 -*-

from odoo import api, models, _


class ProductProduct(models.Model):
    _inherit = 'product.product'

    _dms_watch_fields = (
        "warranty_available"
    )

    # # ------------------------------------------------------------------
    # # DMS outbound helpers
    # # ------------------------------------------------------------------
    # def _dms_build_payload(self):
    #     self.ensure_one()
    #     base_payload = {}
    #     try:
    #         base_payload = super()._dms_build_payload()
    #     except NotImplementedError:
    #         base_payload = {}
    #     except AttributeError:
    #         base_payload = {}

    #     if not isinstance(base_payload, dict):
    #         base_payload = {}

    #     warranty_payload = {
    #         "external_id": f"prod:{self.env.cr.dbname}:{self.id}",
    #         "atpm_id": self.id,
    #         "template_external_id": f"ptmpl:{self.env.cr.dbname}:{self.product_tmpl_id.id}" if self.product_tmpl_id else None,
    #         "warranty_available": bool(self.warranty_available),
    #         "warranty_group_id": self.warranty_group_id.id if self.warranty_group_id else False,
    #         "warranty_group_external_id": self.warranty_group_id and f"wgrp:{self.env.cr.dbname}:{self.warranty_group_id.id}" or False,
    #     }

    #     base_payload.update(warranty_payload)
    #     return base_payload

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if records.env.context.get("dms_skip_master_sync"):
            return records
        records._dms_trigger_template_master_sync()
        return records

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("dms_skip_master_sync"):
            return res
        if vals and set(vals.keys()).intersection(self._dms_watch_fields):
            self._dms_trigger_template_master_sync()
        return res

    def _dms_trigger_template_master_sync(self):
        templates = self.mapped("product_tmpl_id")
        if not templates:
            return
        tmpl_field = templates._dms_sync_enabled_field()
        to_sync = templates.filtered(lambda tmpl: bool(tmpl[tmpl_field]))
        if to_sync:
            to_sync._dms_push_master()
