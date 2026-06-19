# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ProductTemplate(models.Model):
    """ Inherit product.template model """
    _inherit = 'product.template'

    commercial_category = fields.Selection(
        string='Commercial Category',
        selection=[
            ('none', 'None'),
            ('spk', 'SPK'),
            ('accessories', 'Accessories'),
            ('discount_dealer', 'Discount Dealer'),
            ('pkb', 'PKB')
        ],
        default=lambda self: self.categ_id.commercial_category if self.categ_id else False
    )

    @api.onchange('categ_id')
    def _onchange_categ_id(self):
        if self.categ_id:
            self.commercial_category = self.categ_id.commercial_category
        else:
            self.commercial_category = False
