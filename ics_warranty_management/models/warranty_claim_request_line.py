# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class WarrantyClaimRequestLine(models.Model):
    _name = 'warranty.claim.request.line'
    _description = 'Warranty Claim Request Line'
    _check_company_auto = True

    claim_request_id = fields.Many2one(
        'warranty.claim.request',
        string   = _('Warranty Claim Request'),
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

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.price = self.product_id.lst_price
