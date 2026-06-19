# -*- coding: utf-8 -*-

from odoo import models


class RejectedWizard(models.TransientModel):
    _inherit = 'rejected.wizard'

    def reject_document(self):
        super(RejectedWizard, self).reject_document()
        active_id = self._context.get('active_id')
        active_model = self._context.get('active_model')
        document = self.env[active_model].browse(active_id)
        document.button_rejected()
