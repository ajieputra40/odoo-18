# -*- coding: utf-8 -*-
from odoo import models, fields, _, api
from odoo.exceptions import UserError

class LeasingRequest(models.Model):
    _inherit = 'leasing.request'

    state = fields.Selection(selection_add=[('canceled', 'Cancelled')])
    invoice_count = fields.Integer(compute='_compute_invoice_count', store=False)

    def _push_so_to_leasing_approved(self):
        sos = self.mapped('sale_order_id').filtered(
            lambda so: getattr(so, 'sales_type', False) == 'credit' and so.state not in ['sale']
        )
        if sos:
            sos.write({'state': 'leasing_approved'})
        return True

    def _pull_so_back_to_leasing_to_approve(self):
        sos = self.mapped('sale_order_id').filtered(
            lambda so: getattr(so, 'sales_type', False) == 'credit'
        )
        for so in sos:
            lr_states = set(so.leasing_request_ids.mapped('state'))
            if any(s in ('approved', 'done') for s in lr_states):
                continue
            if so.state not in ['leasing_to_approve', 'sale']:
                so.write({'state': 'leasing_to_approve'})
        return True

    def button_draft(self):
        res = super().button_draft()
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def button_to_approve(self):
        res = super().button_to_approve()
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def button_approved(self):
        res = super().button_approved()
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def button_rejected(self):
        res = super().button_rejected()
        # TODO: need review this method below
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals:
            if vals['state'] == 'done':
                self._push_so_to_leasing_approved()
            elif vals['state'] == 'canceled':
                self._pull_so_back_to_leasing_to_approve()
            self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def button_cancel(self):
        res = self.write({'state': 'canceled'})
        self._pull_so_back_to_leasing_to_approve()
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return res

    def action_create_invoice(self):
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return super().action_create_invoice()

    def action_post(self):
        self.mapped('sale_order_id')._sync_internal_approval_from_leasing()
        return True

    def _compute_invoice_count(self):
        for rec in self:
            rec.invoice_count = 1 if rec.leasing_invoice_id else 0

    def action_view_leasing_invoice(self):
        self.ensure_one()
        if self.leasing_invoice_id:
            return {
                'name': _('Invoice'),
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': self.leasing_invoice_id.id,
                'target': 'current',
            }
        return {'type': 'ir.actions.act_window_close'}
