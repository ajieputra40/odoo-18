# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class WarrantyComponent(models.Model):
    _name = 'warranty.component'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'ics.warranty.master.sync.mixin']
    _description = 'Warranty Component'
    _order = 'id desc'
    _check_company_auto = True

    _dms_sync_watch_fields = (
        "name",
        "odometer_km",
        "category",
        "duration_months",
        "active",
        "group_ids",
        "line_ids",
        "dms_sync_enabled",
    )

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
            if rec.dms_last_sync or rec.dms_sync_state == "success":
                raise UserError(_('Cannot delete a synced Warranty Component. You Can Archive it instead.'))
            used_in_cw = self.env['dms.warranty'].sudo().search_count([
                ('component_line_ids.component_id', '=', rec.id)
            ])
            used_in_cr = self.env['dms.warranty.claim'].sudo().search_count([
                ('component_ids', 'in', rec.ids)
            ])
            if used_in_cw or used_in_cr:
                raise UserError(_(
                    'You cannot delete a Warranty Component that is already used in Customer Warranty or Claim Request.'
                ))
        return super().unlink()

    # ------------------------------------------------------------------
    # DMS sync helpers
    # ------------------------------------------------------------------
    def _dms_master_payload(self, dealer_meta):
        components = []
        related_groups = self.env["warranty.group"]

        for component in self:
            components.append(self._dms_component_payload(component, dealer_meta))
            related_groups |= component.group_ids

        payload = {}
        if related_groups:
            payload["groups"] = [
                group._dms_group_payload(dealer_meta)
                for group in related_groups
            ]
        if components:
            payload["components"] = components
        return payload

    def _dms_component_payload(self, component, dealer_meta):
        component.ensure_one()
        payload = {
            "external_id": component._dms_component_external_id(),
            "atpm_id": component.id,
            "category": component.category or "",
            "name": component.name or "",
            "duration_months": component.duration_months,
            "odometer_km": component.odometer_km,
            "active": bool(getattr(component, "active", True)),
            "currency": component.currency_id.name if component.currency_id else None,
            "group_external_ids": [
                group._dms_group_external_id()
                for group in component.group_ids
            ],
            "lines": [],
        }
        if dealer_meta.get("dealer_ids"):
            payload["dealer_ids"] = dealer_meta["dealer_ids"]
        if dealer_meta.get("dealer_external_ids"):
            payload["dealer_external_ids"] = dealer_meta["dealer_external_ids"]

        for line in component.line_ids:
            product = line.product_id
            payload["lines"].append({
                "product_external_id": component._dms_product_external_id(product) if product else None,
                "product_default_code": product.default_code if product else None,
                "product_name": product.display_name if product else None,
                "quantity": line.quantity,
                "price": line.price,
                "currency": line.currency_id.name if line.currency_id else None,
            })
        return payload

    def _dms_component_external_id(self):
        self.ensure_one()
        return f"wcomp:{self.env.cr.dbname}:{self.id}"

    def _dms_product_external_id(self, product):
        if not product:
            return None
        return f"prod:{product.env.cr.dbname}:{product.id}"
