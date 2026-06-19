# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ProductAttribute(models.Model):
    _inherit = "product.attribute"

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company.id)
    company_type = fields.Selection(
        string='Company Type',
        selection=[
            ('odoo_default', 'Odoo Default'),
            ('dealer', 'Dealer, Sparepart & After Sales Services'),
            ('atpm', 'ATPM'),
            ('assembly', 'Assembly')
        ], related='company_id.company_type'
    )
    is_spk_color = fields.Boolean(string="SPK Color", default=False)
