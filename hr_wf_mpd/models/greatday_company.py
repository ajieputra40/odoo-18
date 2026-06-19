# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrGreatdayCompany(models.Model):
    _name = "hr.greatday.company"
    _description = "GreatDay Company Master"
    _order = "name"

    name = fields.Char(required=True)
    company_id = fields.Integer(string="GreatDay Company ID", required=True, index=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("company_id_unique", "unique(company_id)", "GreatDay Company ID must be unique."),
    ]

    @api.depends("name", "company_id")
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = "%s (%s)" % (rec.name, rec.company_id) if rec.company_id else rec.name
