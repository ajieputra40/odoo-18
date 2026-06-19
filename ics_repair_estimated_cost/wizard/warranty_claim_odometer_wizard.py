# -*- coding: utf-8 -*-

from odoo import models


class WarrantyClaimOdometerWizard(models.TransientModel):
    _inherit = 'warranty.claim.odometer.wizard'

    def _create_repair_order(self, vals):
        repair_order = super(WarrantyClaimOdometerWizard, self)._create_repair_order(vals)
        repair_order._onchange_move_ids()
        return repair_order
