from odoo import models, fields

class ProductProduct(models.Model):
    _inherit = "product.product"
    x_external_id = fields.Char(string="External ID (DMS)", index=True)