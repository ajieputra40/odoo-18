# -*- coding: utf-8 -*-

from odoo import models, fields, _


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    expiration_date = fields.Date(string="Expiration Date")
    location_id = fields.Many2one(required=False)
