""" Inherit ResCompany Model """
from odoo import fields, models

class ResCompany(models.Model):
    """ Inherit res.company model """
    _inherit = 'res.company'

    company_type = fields.Selection(
        string='Company Type',
        selection=[
            ('odoo_default', 'Odoo Default'),
            ('dealer', 'Dealer, Sparepart & After Sales Services'),
            ('atpm', 'ATPM'),
            ('assembly', 'Assembly')
        ],
        default='odoo_default'
    )