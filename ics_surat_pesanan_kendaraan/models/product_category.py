""" Inherit ProductCategory Model """
from odoo import fields, models

class ProductCategory(models.Model):
    """ Inherit product.category model """
    _inherit = 'product.category'

    commercial_category = fields.Selection(
        string='Commercial Category',
        selection=[
            ('none', 'None'),
            ('spk', 'SPK'),
            ('accessories', 'Accessories'),
            ('discount_dealer', 'Discount Dealer'),
            ('pkb','PKB')
        ],
        # default='none',
        required=True
    )