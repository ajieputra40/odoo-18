# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class RejectedWizard(models.TransientModel):
    _name = 'rejected.wizard'
    _description = 'Rejected Wizard'

    rejection_message_id = fields.Many2one(
        'rejection.message', string="Rejection Message", required=True)
    model_id = fields.Many2one('ir.model', string="Model", required=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_model = self._context.get('active_model')
        if active_model and "model_id" in fields_list:
            model_id = self.env['ir.model'].search(
                [('model', '=', active_model)], limit=1).id
            res.update(
                {
                    "model_id": model_id,
                }
            )

        return res

    def reject_document(self):
        active_id = self._context.get('active_id')
        active_model = self._context.get('active_model')
        if not active_id or not active_model:
            raise UserError(_("No active document found to reject."))

        document = self.env[active_model].browse(active_id)
        if not document:
            raise UserError(_("The document could not be found."))

        if not document.user_can_approve:
            raise UserError(_("You do not have permission to reject this document."))

        rejection_message = self.rejection_message_id.id

        document.rejecting_matrix(rejection_message)
