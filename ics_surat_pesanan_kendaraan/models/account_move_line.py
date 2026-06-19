# -*- coding: utf-8 -*-

from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    commercial_category = fields.Selection(
        string='Category',
        selection=[
            ('none', 'None'),
            ('spk', 'SPK'),
            ('accessories', 'Accessories'),
            ('discount_dealer', 'Discount Dealer'),
            ('pkb', 'PKB')
        ],
        related="product_id.product_tmpl_id.commercial_category",
        store=True
    )
