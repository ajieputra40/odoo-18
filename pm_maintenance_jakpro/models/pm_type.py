# -*- coding: utf-8 -*-
from odoo import models, fields

class PMType(models.Model):
    _name = "pm.type"
    _description = "PM Type Master"
    _order = "name"

    name = fields.Char(required=True)
