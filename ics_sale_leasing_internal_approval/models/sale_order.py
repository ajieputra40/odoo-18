# -*- coding: utf-8 -*-

from odoo import models, fields, _, api
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    state = fields.Selection(
        selection_add=[('internal_approved', 'Internal Approved')],
        ondelete={'internal_approved': 'set default'},
    )

    confirm_clicked = fields.Boolean(
        string="Confirm clicked (for leasing)",
        default=False
    )

    leasing_account_id = fields.Many2one(
        compute="_compute_leasing_account_id"
    )

    @api.depends('leasing_request_ids.state')
    def _compute_leasing_account_id(self):
        """
        Compute the leasing account from the latest related leasing request.

        Logic:
            - Only consider `leasing_request_ids` where state is one of:
              ['done', 'approved', 'to_approve'].
            - Sort the valid requests by `create_date` descending.
            - Take the most recent request (first in sorted list).
            - Assign its `account_id` to `leasing_account_id`.

        If no valid leasing requests are found, the field is set to False.
        """
        for rec in self:
            valid_requests = rec.leasing_request_ids.filtered(
                lambda r: r.state in ['done', 'approved', 'to_approve']
            )
            last_request = valid_requests.sorted('create_date', reverse=True)[:1]
            rec.leasing_account_id = last_request.leasing_partner_id.id if last_request else False

    def new_action_confirm(self):
        to_unlock = self.filtered(
            lambda o: o.state == 'internal_approved'
            and getattr(o, 'sales_type', False) == 'credit'
            and not o.confirm_clicked
        )
        normal = self - to_unlock

        res = True
        if normal:
            res = super(SaleOrder, normal).action_confirm()
        if to_unlock:
            to_unlock.write({'confirm_clicked': True})
        return res

    def _after_matrix_approved_move_to_internal(self):
        targets = self.filtered(lambda o: getattr(o, 'sales_type', False) == 'credit')
        if targets:
            targets.write({'state': 'internal_approved', 'confirm_clicked': True})
        return True

    def button_approved(self):
        res = True
        if hasattr(super(SaleOrder, self), 'button_approved'):
            res = super(SaleOrder, self).button_approved()
        self._after_matrix_approved_move_to_internal()
        return res

    def approving_matrix(self):
        res = True
        if hasattr(super(SaleOrder, self), 'approving_matrix'):
            res = super(SaleOrder, self).approving_matrix()
        self._after_matrix_approved_move_to_internal()
        return res

    def write(self, vals):
        res = super(SaleOrder, self).write(vals)
        if not self.env.context.get('skip_confirm_flag'):
            to_flag = self.filtered(
                lambda o: o.state == 'internal_approved'
                and getattr(o, 'sales_type', False) == 'credit'
                and not o.confirm_clicked
            )
            if to_flag:
                to_flag.with_context(skip_confirm_flag=True).write({'confirm_clicked': True})
        """
        Assigns a new SPK number to the sale order if the state changes to 'internal_approved'
        and the order does not already have an SPK number.
        """
        if vals.get('state') == 'internal_approved':
            for order in self:
                if not order.spk_number:
                    order.spk_number = self.env['ir.sequence'].next_by_code('spk.sequence')
        return res

    def _sync_internal_approval_from_leasing(self):
        for so in self:
            leasings = so.leasing_request_ids
            if not leasings:
                continue
            all_ok = all(l.state in ('approved', 'done') for l in leasings)
            any_ng = any(l.state in ('rejected',) for l in leasings)

    def action_create_leasing_request(self):
        self.ensure_one()
        if getattr(self, 'order_type', False) == 'repairs':
            raise UserError(_('Leasing approval is not applicable for repair orders.'))
        leasing_vals = self._prepare_vals_leasing() if hasattr(self, '_prepare_vals_leasing') else {
            'sale_order_id': self.id,
            'partner_id': self.partner_id.id,
            'amount': self.amount_total,
            'unit_price': self.amount_total,
            'currency_id': self.currency_id.id,
            'company_id': self.company_id.id,
        }
        leasing = self.env['leasing.request'].create(leasing_vals)
        self.state = 'leasing_to_approve'
        return {
            'name': _('Leasing Request'),
            'type': 'ir.actions.act_window',
            'res_model': 'leasing.request',
            'view_mode': 'form',
            'res_id': leasing.id,
            'target': 'current',
        }
