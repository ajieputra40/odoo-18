# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class WarrantyComponentLine(models.Model):
    _name = 'warranty.component.line'
    _description = 'Warranty Component Product'
    _check_company_auto = True

    component_id = fields.Many2one(
        'warranty.component',
        string   = _('Warranty Component'),
        required = True,
        ondelete = 'cascade',
    )
    product_id = fields.Many2one(
        'product.product',
        string   = _('Product'),
        domain   = [('sale_ok', '=', True)],
        required = True,
    )
    quantity = fields.Float(
        string   = _('Quantity'),
        default  = 1.0,
        required = True,
    )
    price = fields.Monetary(
        string        = _('Price'),
        currency_field= 'currency_id',
        required      = True,
        default       = 0.0,
    )
    currency_id = fields.Many2one(
        'res.currency',
        string   = _('Currency'),
        default  = lambda self: self.env.company.currency_id.id,
        readonly = True,
    )

    _sql_constraints = [
        ('quantity_non_zero', 'CHECK(quantity != 0)', _('The quantity must not be zero.'))
    ]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.price = self.product_id.lst_price
