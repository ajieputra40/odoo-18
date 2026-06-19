# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class TermsCondition(models.Model):
    _name = 'terms.condition'
    _description = 'To Set Up terms and condition'

    name = fields.Char(string="Name")
    type = fields.Selection([
        ('spk', 'SPK')
    ])
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    content = fields.Html(string='Content')