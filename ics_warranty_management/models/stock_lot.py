# -*- coding: utf-8 -*-

from odoo import _, fields, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    warranty_claim_request_count = fields.Integer(
        string='Warranty Claims',
        compute='_compute_warranty_claim_request_count',
    )

    def _compute_warranty_claim_request_count(self):
        claim_model = self.env['warranty.claim.request']
        for lot in self:
            lot.warranty_claim_request_count = claim_model.search_count([('lot_id', '=', lot.id)])

    def action_view_warranty_claim_requests(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Warranty Claim Requests'),
            'res_model': 'warranty.claim.request',
            'view_mode': 'list,form',
            'domain': [('lot_id', '=', self.id)],
            'target': 'current',
            'context': {
                'default_lot_id': self.id,
            },
        }
