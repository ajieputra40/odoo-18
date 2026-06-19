# -*- coding: utf-8 -*-

from odoo import fields, models, _
from odoo.exceptions import UserError


class WarrantyGroup(models.Model):
    _name = 'warranty.group'
    _inherit = ['ics.warranty.master.sync.mixin']
    _description = 'Warranty Group'
    _order = 'id desc'
    _check_company_auto = True

    _dms_sync_watch_fields = (
        "name",
        "active",
        "component_ids",
        "dms_sync_enabled",
    )

    name = fields.Char(
        string   = _('Name'),
        required = True,
    )
    company_id = fields.Many2one(
        'res.company',
        string   = _('Company'),
        index    = True,
    )
    component_ids = fields.Many2many(
        comodel_name = 'warranty.component',
        relation     = 'warranty_component_group_rel',
        column1      = 'group_id',
        column2      = 'component_id',
        string       = _('Warranty Component'),
    )
    active = fields.Boolean(
        string=_('Active'),
        default=True,
    )

    # ------------------------------------------------------------------
    # DMS sync helpers
    # ------------------------------------------------------------------
    def _dms_master_payload(self, dealer_meta):
        groups = [record._dms_group_payload(dealer_meta) for record in self]
        return {"groups": groups} if groups else {}

    def _dms_group_payload(self, dealer_meta):
        self.ensure_one()
        payload = {
            "external_id": self._dms_group_external_id(),
            "atpm_id": self.id,
            "name": self.name or "",
            "active": bool(self.active),
        }
        component_external_ids = [
            component._dms_component_external_id()
            for component in self.component_ids
        ]
        if component_external_ids:
            payload["component_external_ids"] = component_external_ids
        if dealer_meta.get("dealer_ids"):
            payload["dealer_ids"] = dealer_meta["dealer_ids"]
        if dealer_meta.get("dealer_external_ids"):
            payload["dealer_external_ids"] = dealer_meta["dealer_external_ids"]
        return payload

    def _dms_group_external_id(self):
        self.ensure_one()
        return f"wgrp:{self.env.cr.dbname}:{self.id}"

    def unlink(self):
        for rec in self:
            if rec.dms_last_sync or rec.dms_sync_state == "success":
                raise UserError(_("Cannot delete a synced Warranty Group. You Can Archive it instead."))
        return super().unlink()
