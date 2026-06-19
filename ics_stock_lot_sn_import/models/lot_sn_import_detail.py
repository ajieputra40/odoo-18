# -*- coding: utf-8 -*-

from odoo import models, fields, _


class LotSNImportDetail(models.Model):
    _name = 'lot.sn.import.detail'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Lot SN Import Detail"

    lot_sn = fields.Char(string="Lot/Serial Number")
    expiration_date = fields.Char(
        string="Expiration Date", default=lambda self: fields.datetime.now().strftime('%m/%d/%Y'))
    product_id = fields.Many2one(
        'product.product', string='Product', related='lot_sn_id.picking_line.product_id')
    lot_sn_id = fields.Many2one('lot.sn.import', string="Lot/SN Import")
    quantity = fields.Float(string='Quantity')
    available_quantity = fields.Float(
        string='Available Quantity', related='product_id.qty_available')
    reserved_quantity = fields.Float(string='Reserved Quantity')
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company)
