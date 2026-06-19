# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PMSite(models.Model):
    _name = "pm.site"
    _description = "PM Site Master"
    _order = "name"

    name = fields.Char("Site Name", required=True)
    site_code = fields.Char("Site ID", required=True, index=True)
    address = fields.Char("Address")
    location_name = fields.Char("Location")
    type_id = fields.Many2one("pm.type", string="Type")

    _sql_constraints = [
        ("site_code_unique", "unique(site_code)", "Site ID must be unique!")
    ]
