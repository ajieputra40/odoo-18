# -*- coding: utf-8 -*-

from odoo import fields, models, _


class WarrantyGroup(models.Model):
    _name = 'warranty.group'
    _description = 'Warranty Group'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(
        string   = _('Name'),
        required = True,
    )

    company_id = fields.Many2one(
        'res.company',
        string   = _('Company'),
        index    = True,
    )
    component_ids = fields.Many2many(
        comodel_name = 'warranty.component',
        relation     = 'warranty_component_group_rel',
        column1      = 'group_id',
        column2      = 'component_id',
        string       = _('Warranty Component'),
    )
    active = fields.Boolean(
        string=_('Active'),
        default=True,
    )
