# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class WarrantyGroup(models.Model):
    _inherit = "warranty.group"

    atpm_external_id = fields.Char(string="ATPM External ID", index=True)
    #fixing warranty
    x_external_id = fields.Char(string="External ID (DMS)", index=True)
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)

    _sql_constraints = [
        (
            "warranty_group_atpm_external_unique",
            "unique(atpm_external_id, company_id)",
            "ATPM external ID must be unique per warranty group and company.",
        ),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Group can only be created from ATPM sync."))
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Group can only be updated from ATPM sync."))
        return super().write(vals)

    def unlink(self):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Group cannot be deleted in DMS. Delete it from ATPM."))
        return super().unlink()


class WarrantyComponent(models.Model):
    _inherit = "warranty.component"

    atpm_external_id = fields.Char(string="ATPM External ID", index=True)
    #fixing warranty
    x_external_id = fields.Char(string="External ID (DMS)", index=True)
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    warranty_group_id = fields.Many2one(
        'warranty.group',
        string  = _('Warranty Group'),
        domain  = "['|', ('company_id', '=', company_id), ('company_id', '=', False)]",
    )

    _sql_constraints = [
        (
            "warranty_component_atpm_external_unique",
            "unique(atpm_external_id, company_id)",
            "ATPM external ID must be unique per warranty component and company.",
        ),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Component can only be created from ATPM sync."))
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Component can only be updated from ATPM sync."))
        return super().write(vals)

    def unlink(self):
        if not self.env.context.get("allow_atpm_master_sync"):
            raise UserError(_("Warranty Component cannot be deleted in DMS. Delete it from ATPM."))
        return super().unlink()
