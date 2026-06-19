""" Inherit ProductCategory Model """
from odoo import fields, models

class ProductCategory(models.Model):
    """ Inherit product.category model """
    _inherit = 'product.category'

    logo = fields.Binary(string='Brand Logo')