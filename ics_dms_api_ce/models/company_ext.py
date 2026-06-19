# -*- coding: utf-8 -*-
from odoo import models, fields

class ResCompany(models.Model):
    _inherit = "res.company"

    x_external_id = fields.Char(string="External ID (ATPM)", index=True)
    x_company_code = fields.Char(string="Company Code (ATPM/DMS)", index=True)
