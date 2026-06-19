# -*- coding: utf-8 -*-

from odoo import fields, models


class PartnerGroup(models.Model):
    _name = 'partner.group'
    _description = 'Set Up Partner Group'

    name = fields.Char(string="Name")
    type = fields.Selection(
        string='Type',
        selection=[
            ('sales_purchase', 'Sales & Purchase'),
            ('sales', 'Sales'),
            ('purchase', 'Purchase')
        ],
        default='sales_purchase'
    )
    company_ids = fields.Many2many(
        'res.company',
        'res_company_partner_group_rel',
        'partner_group_id',
        'company_id',
        string='Company'
    )
