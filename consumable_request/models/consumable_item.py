# -*- coding: utf-8 -*-
from odoo import models, fields

class ConsumableItem(models.Model):
    _name = 'consumable.item'
    _description = 'Consumable Item'
    _order = 'code'
    _rec_name = 'name'

    code = fields.Char(string='Item Code', required=True, index=True)
    name = fields.Char(string='Item Name', required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Item Code must be unique.'),
    ]

    def name_get(self):
        res = []
        for rec in self:
            display = f"[{rec.code}] {rec.name}" if rec.code else rec.name
            res.append((rec.id, display))
        return res