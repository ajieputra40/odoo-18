# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class WarrantyComponent(models.Model):
    _name = 'warranty.component'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Warranty Component'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(
        string = _('Name'),
        required = True,
    )
    category = fields.Selection(
        [('coupon', 'Coupon'), ('warranty', 'Warranty')],
        string=_('Category'),
        help=_('Category of the warranty group: Coupon or Warranty'),
    )
    group_ids = fields.Many2many(
        comodel_name = 'warranty.group',
        relation    = 'warranty_component_group_rel',
        column1     = 'component_id',
        column2     = 'group_id',
        string      = _('Warranty Group'),
    )
    line_ids = fields.One2many(
        comodel_name = 'warranty.component.line',
        inverse_name = 'component_id',
        string       = _('Products'),
    )
    odometer_km = fields.Integer(
        string   = _('Odometers (KM)'),
        required = True,
    )
    duration_months = fields.Integer(
        string   = _('Duration (Months)'),
        required = True,
        default  = 12,
        help     = _('Length of the warranty for this component in months.'),
    )
    warranty_cost = fields.Monetary(
        string      = _('Warranty Cost'),
        currency_field = 'currency_id',
        compute     = '_compute_warranty_cost',
        store       = True,
        readonly    = True,
    )
    currency_id = fields.Many2one(
        'res.currency',
        string   = _('Currency'),
        default  = lambda self: self.env.company.currency_id.id,
        readonly = True,
    )
    active = fields.Boolean(
        string  = _('Active'),
        default = True,
    )
    company_id = fields.Many2one(
        'res.company',
        string   = _('Company'),
        index    = True,
        readonly = True,
    )

    @api.depends('line_ids.quantity', 'line_ids.price')
    def _compute_warranty_cost(self):
        for rec in self:
            rec.warranty_cost = sum(l.quantity * l.price for l in rec.line_ids)

    @api.constrains('duration_months')
    def _check_duration_months(self):
        for rec in self:
            if rec.duration_months <= 0:
                raise ValidationError(_('Duration (Months) must be greater than zero.'))

    @api.constrains('odometer_km')
    def _check_odometer_km(self):
        for rec in self:
            if rec.odometer_km <= 0:
                raise ValidationError(_('Odometers (KM) must be greater than zero.'))

    def unlink(self):
        # Prevent delete if referenced in customer.warranty or warranty.claim.request
        for rec in self:
            used_in_cw = self.env['customer.warranty'].sudo().search_count([
                ('component_line_ids.component_id', '=', rec.id)
            ])
            used_in_cr = self.env['warranty.claim.request'].sudo().search_count([
                ('component_id', '=', rec.id)
            ])
            if used_in_cw or used_in_cr:
                raise UserError(_(
                    'You cannot delete a Warranty Component that is already used in Customer Warranty or Claim Request.'
                ))
        return super().unlink()
