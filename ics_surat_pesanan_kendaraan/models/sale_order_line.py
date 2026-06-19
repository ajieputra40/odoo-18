# -*- coding: utf-8 -*-

from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    commercial_category = fields.Selection(
        string='Category',
        selection=[
            ('none', 'None'),
            ('spk', 'SPK'),
            ('accessories', 'Accessories'),
            ('discount_dealer', 'Discount Dealer'),
            ('pkb', 'PKB')
        ],
        related="product_template_id.commercial_category"
    )
