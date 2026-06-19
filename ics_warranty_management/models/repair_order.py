# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    warranty_claim_request_ids = fields.Many2many(
        'warranty.claim.request',
        string   = _('Warranty Claim Requests'),
    )
    odometer_actual_km = fields.Integer(
        string   = _('Odometer Actual (KM)'),
        required = True,
        default  = False,
    )

    @api.constrains('odometer_actual_km')
    def _check_odometer_actual_km(self):
        for rec in self:
            if rec.odometer_actual_km <= 0:
                raise ValidationError(_('Odometer Actual (KM) must be greater than zero.'))

    def action_validate(self):
        res = super().action_validate()
        for rec in self:
            claims_to_progress = rec.warranty_claim_request_ids.filtered(lambda c: c.state != 'in_progress')
            if claims_to_progress:
                claims_to_progress.action_in_progress_change_state()
        return res

    def action_repair_end(self):
        res = super().action_repair_end()
        for rec in self:
            if rec.warranty_claim_request_ids:
                rec.warranty_claim_request_ids.action_claim_change_state()
            rec.move_ids._check_demand_vs_warranty()
        return res

    def action_repair_cancel(self):
        res = super().action_repair_cancel()
        for rec in self:
            if rec.warranty_claim_request_ids:
                rec.warranty_claim_request_ids.with_context(repair=True).action_active_warranty()
        return res