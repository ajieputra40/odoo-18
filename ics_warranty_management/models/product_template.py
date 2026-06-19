# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    warranty_available = fields.Boolean(
        string  = _('Warranty Available'),
        help    = _('Enable to allow this product to be sold with warranty.'),
    )
    warranty_group_id = fields.Many2one(
        'warranty.group',
        string  = _('Warranty Group'),
        # domain  = "['|', ('company_id', '=', company_id), ('company_id', '=', False)]",
    )

    @api.onchange('warranty_available')
    def _onchange_warranty_available(self):
        if not self.warranty_available:
            self.warranty_group_id = False

    @api.constrains('warranty_available', 'warranty_group_id')
    def _check_warranty_fields(self):
        for rec in self:
            if rec.warranty_available and not rec.warranty_group_id:
                raise ValidationError(_('Warranty Group is required when Warranty Available is enabled.'))
