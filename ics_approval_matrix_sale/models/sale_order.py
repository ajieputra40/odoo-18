# -*- coding: utf-8 -*-

from odoo import api, fields, models, _

_STATES = [
    ("to_approve", "Waiting Approval"),
    ("rejected", "Rejected"),
]


class SaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ["sale.order", "approval.matrix.mixin"]

    url_link = fields.Char(string="Url")
    state = fields.Selection(
        selection_add=_STATES,
    )

    def generate_so_link(self):
        id = '/web#id='+str(self.id)
        model = '&model=sale.order'
        view_type = '&view_type=form'
        action = '&action=' + \
            str(self.env.ref('sale.action_quotations_with_onboarding').id)
        cids = '&cids='+str(self.env.user.id)
        menu_id = '&menu_id' + \
            str(self.env.ref('sale.menu_sale_order').id)
        key = self.env['ir.config_parameter'].search(
            [('key', '=', 'web.base.url')], limit=1).value
        value = key+id+action+model+view_type+cids+menu_id
        self.url_link = value
        return value

    @api.model
    def search_request_to_approve(self, operator, operand):
        """ Get the list of request that need to be approved by the current user """
        request = self.env['sale.order'].search([
            ('state', '=', 'to_approve'),
        ])
        if request:
            request_to_approve = []
            for each_request in request:
                if each_request.user_can_approve:
                    request_to_approve.append(each_request.id)
            return [('id', 'in', request_to_approve)]
        else:
            return [('id', '=', '0')]

    user_can_approve = fields.Boolean(search=search_request_to_approve)

    def button_to_approve(self):
        '''
        Action to confirm the Sale Order
        '''
        for this in self:
            this.sudo().checking_approval_matrix(
                add_approver_as_follower=True, require_approver=False, send_notification=False)
        to_confirm = self.filtered(lambda t: not t.approval_ids or t.approved)
        other_so = self - to_confirm
        if other_so:
            other_so.write({
                'state': 'to_approve'
            })
            template = self.env.ref(
                'ics_approval_matrix_sale.request_approval_sale_order_email_template', raise_if_not_found=False)
            approval = other_so.approval_ids.sorted(
                lambda approver: approver.approver_seq)
            recipient_list = approval[0].approver_ids.mapped('partner_id').ids
            recipient = ','.join(str(each_recipient)
                                 for each_recipient in recipient_list)
            template.sudo().partner_to = recipient
            template.send_mail(self.id, force_send=True)
            # return mail_approval
        if to_confirm:
            return self.write({"state": "to_approve"})

        return {}

    def action_draft(self):
        super().action_draft()
        orders = self.filtered(lambda s: s.state in ['rejected'])
        if self.approval_ids:
            self.approval_ids.unlink()
            self.write({
                'rejected': 0,
            })

        return orders.write({
            'state': 'draft',
            'signature': False,
            'signed_by': False,
            'signed_on': False,
        })

    def button_approved(self, force=False):
        for this in self:
            this.sudo().checking_approval_matrix(
                add_approver_as_follower=False,
                require_approver=False,
                send_notification=False
            )
        to_confirm = self.filtered(lambda t: not t.approval_ids or t.approved)

        if to_confirm:
            # pindah ke state internal_approved tapi TIDAK memanggil action_confirm
            to_confirm.write({'state': 'internal_approved'})
        return {}

    def _confirmation_error_message(self):
        """ Return whether order can be confirmed or not if not then returm error message. """
        self.ensure_one()
        if self.state not in {'draft', 'sent', 'to_approve', 'leasing_approved', 'internal_approved'}:
            return _("Some orders are not in a state requiring confirmation.")
        if any(
            not line.display_type
            and not line.is_downpayment
            and not line.product_id
            for line in self.order_line
        ):
            return _("A line on these orders missing a product, you cannot confirm it.")

        return False

    def approving_matrix(self):
        '''
        Button to process the Sale Order after get the approval.
        '''
        origin_missing_approval = self.approval_ids.filtered(
            lambda approval: not approval.approved).sorted(lambda approval: approval.approver_seq)
        res = super(SaleOrder, self).approving_matrix()
        current_missing_approval = self.approval_ids.filtered(
            lambda approval: not approval.approved).sorted(lambda approval: approval.approver_seq)
        missing_approval = origin_missing_approval - current_missing_approval

        if self.approved:
            return self.button_approved()

        elif missing_approval:
            recipient_list = current_missing_approval[0].approver_ids.mapped(
                'partner_id').ids
            recipient = ','.join(str(each_recipient)
                                 for each_recipient in recipient_list)
            template = self.env.ref(
                'ics_approval_matrix_sale.request_approval_sale_order_email_template', raise_if_not_found=False)
            template.partner_to = recipient
            template.send_mail(self.id, force_send=True)
        return res

    def button_rejected(self):
        return self.write({"state": "rejected"})

    def button_reject(self):
        self.open_reject_message_wizard()

    def open_reject_message_wizard(self):
        self.ensure_one()

        action = self.env['ir.actions.actions']._for_xml_id(
            'ics_approval_matrix.action_rejected_wizard')

        action['context'] = {
        }
        return action
