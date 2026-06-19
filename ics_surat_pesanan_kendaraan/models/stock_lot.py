# -*- coding: utf-8 -*-

from odoo import fields, models, _


class StockLot(models.Model):
    _inherit = 'stock.lot'

    skel_number = fields.Char(string="VIN Number")
    engine_number = fields.Char(string="Dynamo Number")
    stnk_number = fields.Char(string="Plat Number")
    production_year = fields.Char(string="Tahun Produksi")
