# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


CANCEL_STATES = ('canceled') 


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    leasing_request_ids = fields.One2many(
        'leasing.request', 'sale_order_id', string='Leasing Requests')
    count_leasing_request_ids = fields.Integer(
        compute="_compute_leasing_request")
    leasing_state = fields.Selection([
        ('waiting', 'Waiting'),
        ('approved', 'Approved')
    ], string='Leasing State', compute='_compute_leasing_state', store=True)

    has_lr_all_canceled_or_rejected = fields.Boolean(
        compute='_compute_lr_vis_flags', store=False)
    has_lr_any_to_approve = fields.Boolean(
        compute='_compute_lr_vis_flags', store=False)

    state = fields.Selection(
        selection_add=[
            ("leasing_to_approve", "Waiting Leasing Approval"),
            ("leasing_approved", "Leasing Approved"),
        ],
        ondelete={
            'leasing_to_approve': 'set default',
            'leasing_approved': 'set default',
        }
    )

    @api.depends('leasing_request_ids.state')
    def _compute_leasing_state(self):
        for order in self:
            if order.leasing_request_ids:
                if all(leasing.state in ['approved', 'done'] for leasing in order.leasing_request_ids):
                    order.leasing_state = 'approved'
                elif any(leasing.state in ['draft', 'to_approve'] for leasing in order.leasing_request_ids):
                    order.leasing_state = 'waiting'
                else:
                    order.leasing_state = False
            else:
                order.leasing_state = False

    @api.depends('leasing_request_ids')
    def _compute_leasing_request(self):
        for order in self:
            order.count_leasing_request_ids = len(order.leasing_request_ids.ids)

    @api.depends('leasing_request_ids.state')
    def _compute_lr_vis_flags(self):
        for so in self:
            states = set(so.leasing_request_ids.mapped('state'))
            if not states:
                so.has_lr_all_canceled_or_rejected = False
                so.has_lr_any_to_approve = False
                continue
            so.has_lr_all_canceled_or_rejected = all(
                s == 'rejected' or s in CANCEL_STATES for s in states
            )
            so.has_lr_any_to_approve = ('to_approve' in states)

    def action_create_leasing_request(self):
        self.ensure_one()
        if getattr(self, 'order_type', False) == 'repairs':
            raise UserError(_('Leasing approval is not applicable for repair orders.'))
        leasing_vals = self._prepare_vals_leasing()
        leasing_id = self.env['leasing.request'].create(leasing_vals)
        self.state = 'leasing_to_approve'
        return {
            'name': 'Leasing Request',
            'type': 'ir.actions.act_window',
            'res_model': 'leasing.request',
            'view_mode': 'form',
            'res_id': leasing_id.id,
            'target': 'current',
        }

    def _prepare_vals_leasing(self):
        self.ensure_one()
        return {
            'sale_order_id': self.id,
            'partner_id': self.partner_id.id,
            'amount': self.amount_total,
            'unit_price': self.amount_total,
            'currency_id': self.currency_id.id,
            'company_id': self.company_id.id
        }

    def action_open_leasing_request(self):
        self.ensure_one()
        return {
            'name': 'Leasing Request',
            'type': 'ir.actions.act_window',
            'res_model': 'leasing.request',
            'view_mode': 'list,form',
            'domain': [('sale_order_id', '=', self.id)],
            'target': 'current',
        }

    def _create_invoices(self, grouped=False, final=False, date=None):
        invoices = super(SaleOrder, self)._create_invoices(
            grouped=grouped, final=final, date=date)

        if self.count_leasing_request_ids:
            draft_invoices = invoices.filtered(lambda inv: inv.state == 'draft')[:1]
            leasing_requests = self.leasing_request_ids.filtered(
                lambda leasing: leasing.state in ['draft', 'to_approve', 'approved'] and not leasing.invoice_id)
            leasing_requests.write({
                'invoice_id': draft_invoices.id if draft_invoices else False
            })

        return invoices

    def _leasing_confirmation_block_reason(self):
      
        self.ensure_one()
        lrs = self.leasing_request_ids
        if not lrs:
            return 'no_lr'

        states = set(lrs.mapped('state'))

        if 'to_approve' in states:
            return 'pending'

        if any(s in ('approved', 'done') for s in states):
            return False

        if all(s == 'rejected' or s in CANCEL_STATES for s in states):
            return 'all_canceled_or_rejected'

        return False

    def action_confirm(self):
        for order in self:
            if getattr(order, 'order_type', False) == 'repairs':
                continue
            reason = order._leasing_confirmation_block_reason()
            if reason == 'pending':
                raise UserError(_("The Leasing Request is still pending approval."))
            elif reason == 'all_canceled_or_rejected':
                raise UserError(_("The Leasing Request has been Canceled or Rejected. Please create a new Leasing Request"))
            # elif reason == 'no_lr':
            #     raise UserError(_("Please create a Leasing Request before confirming this Sales Order."))
        return super(SaleOrder, self).action_confirm()

    def button_to_approve(self):
        for order in self:
            has_leasing_started = (order.state == 'leasing_to_approve')

            # Downpayment in 'done'
            dp_done = self.env['so.downpayment'].sudo().search([
                ('sale_order_id', '=', order.id),
                ('state', '=', 'done'),
            ], limit=1)
            has_booking_dp_done = bool(dp_done)

            # Downpayment exists but not done
            dp_not_done = self.env['so.downpayment'].sudo().search([
                ('sale_order_id', '=', order.id),
                ('state', '!=', 'done'),
            ], limit=1)
            has_booking_dp_not_done = bool(dp_not_done)

            if order.sales_type == 'credit':
                if not (has_leasing_started or has_booking_dp_done):
                    if has_booking_dp_not_done:
                        raise UserError(_("The Booking Fee/DP has been created but is not done."))
                    else:
                        raise UserError(_("Please create the Booking Fee/DP or Leasing Request first."))

        return super(SaleOrder, self).button_to_approve()
