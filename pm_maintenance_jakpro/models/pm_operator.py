# -*- coding: utf-8 -*-
from odoo import models, fields

class PMOperator(models.Model):
    _name = "pm.operator"
    _description = "PM Operator Master"
    _order = "name"

    name = fields.Char(required=True)
