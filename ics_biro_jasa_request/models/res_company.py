""" Inherit ResCompany Model """
from odoo import fields, models

class ResCompany(models.Model):
    """ Inherit res.company model """
    _inherit = 'res.company'


    biro_jasa_product_template_id = fields.Many2one(
        'product.product',
        string="Product")