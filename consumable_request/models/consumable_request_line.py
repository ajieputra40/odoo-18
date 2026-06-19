# -*- coding: utf-8 -*-
from odoo import models, fields

class ConsumableRequestLine(models.Model):
    _name = 'consumable.request.line'
    _description = 'Consumable Request Line'

    request_id = fields.Many2one(
        'consumable.request',
        string="Request Reference",
        ondelete='cascade',
        required=True,
        index=True,
    )
    item_id = fields.Many2one(
        'consumable.item',
        string="Item",
        required=True,
        ondelete='restrict',
        domain="[('active','=',True)]",
    )
    quantity = fields.Float(string="Quantity", required=True, default=1.0)