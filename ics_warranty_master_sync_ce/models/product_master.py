# -*- coding: utf-8 -*-

from odoo import models, fields


class ProductTemplate(models.Model):
    _inherit = "product.template"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ProductProduct(models.Model):
    _inherit = "product.product"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)