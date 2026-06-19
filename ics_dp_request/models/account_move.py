# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountMove(models.Model):
    _inherit = 'account.move'
    
    timesheet_count = fields.Char()

    def act_open_dp_reconcile(self):
        context = dict(self.env.context or {})
        context.update({'active_id': self.id})
        return {
            'name': 'DP Reconcile',
            'type': 'ir.actions.act_window',
            'res_model': 'dp.reconcile.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': context,
        }
    

