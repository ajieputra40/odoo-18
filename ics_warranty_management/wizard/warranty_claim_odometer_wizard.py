# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class WarrantyClaimOdometerWizard(models.TransientModel):
    _name = 'warranty.claim.odometer.wizard'
    _description = 'Warranty Claim Odometer Wizard'

    claim_ids = fields.Many2many(
        'warranty.claim.request',
        string   = _('Warranty Claim Request'),
        required = True,
    )
    odometer_actual_km = fields.Integer(
        string   = _('Odometer Actual (KM)'),
        required = True,
    )

    @api.constrains('odometer_actual_km')
    def _check_odometer_actual_km(self):
        for wizard in self:
            if wizard.odometer_actual_km <= 0:
                raise ValidationError(_('Odometer Actual (KM) must be greater than zero.'))

    def action_confirm(self):
        if not self.claim_ids:
            raise UserError(_('Please set the related warranty claim requests.'))

        if any(not claim.component_id for claim in self.claim_ids):
            raise UserError(_('Please define a warranty component on all claim requests before creating a repair order.'))

        # Filter claims that can be processed based on odometer logic
        valid_claims = self.claim_ids.filtered(lambda claim: not claim.odometer_km or self.odometer_actual_km <= claim.odometer_km)
        invalid_claims = self.claim_ids - valid_claims

        notification = None
        if invalid_claims:
            invalid_claim_names = ', '.join(invalid_claims.mapped('name'))
            notification = {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'warning',
                    'sticky': True,
                    'message': _('The following claims cannot be processed because the actual odometer exceeds the warranty limit: %s') % invalid_claim_names,
                    'next': {'type': 'ir.actions.act_window_close'},
                }
            }

        if not valid_claims:
            raise UserError(_('No valid claims to process.'))

        # Prepare repair order values for valid claims
        main_claim = valid_claims[0]
        repair_vals = main_claim._prepare_repair_vals(odometer_actual_km=self.odometer_actual_km)
        repair_vals['warranty_claim_request_ids'] = [(6, 0, valid_claims.ids)]

        # Collect all operation lines from valid claims
        ops_cmds = []
        for claim in valid_claims:
            ops_cmds.extend(claim._prepare_operation_commands())

        if ops_cmds:
            repair_vals['move_ids'] = ops_cmds

        # Create a single repair order
        repair = self._create_repair_order(repair_vals)

        # Update valid claims
        valid_claims.write({'repair_id': repair.id})
        valid_claims.action_in_progress_change_state()

        action = {
            'type': 'ir.actions.act_window',
            'name': _('Repair Orders'),
            'res_model': 'repair.order',
            'view_mode': 'list,form',
            'domain': [('id', '=', repair.id)],
            'target': 'current',
        }

        return notification or action

    def _create_repair_order(self, vals):
        return self.env['repair.order'].create(vals)
