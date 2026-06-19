# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AccountPayment(models.Model):
    _name = "account.payment"
    _inherit = ["account.payment", "approval.matrix.mixin"]

    url_link = fields.Char(string="Url")
    state = fields.Selection(
        selection_add=[
            ("to_approve", "Waiting Approval"),
        ],
        ondelete={'to_approve': 'set default'}
    )

    def write(self, vals):
        res = super().write(vals)
        if self.state == 'paid' and self.move_id:
            self.move_id.filtered(lambda m: m.state == 'to_approve').action_post()
            self._synchronize_to_moves(set(vals.keys()))
        return res

    @api.constrains('state', 'move_id')
    def _check_move_id(self):
        for payment in self:
            if (
                payment.state not in ('draft', 'canceled', 'to_approve')
                and not payment.move_id
                and payment.outstanding_account_id
            ):
                raise ValidationError(_("A payment with an outstanding account cannot be confirmed without having a journal entry."))

    def _needs_approval_before_post(self):
        """
        Return True if this payment must wait for an Approval Matrix
        instead of being posted immediately from the wizard.
        (Replace the body with whatever rule you want.)
        """
        self.ensure_one()
        if self.payment_type == 'outbound':
            self.sudo().checking_approval_matrix(
                    add_approver_as_follower=False, require_approver=False, send_notification=False)
        return not self.approved and self.approval_ids

    def generate_payment_link(self):
        id = '/web#id='+str(self.id)
        model = '&model=account.payment'
        view_type = '&view_type=form'
        action = '&action='+str(self.env.ref('account.action_account_payments_payable').id)
        cids = '&cids='+str(self.env.user.id)
        menu_id = '&menu_id'+str(self.env.ref('account.menu_action_account_payments_payable').id)
        key = self.env['ir.config_parameter'].search([('key', '=', 'web.base.url')], limit=1).value
        value = key+id+action+model+view_type+cids+menu_id
        self.url_link = value
        return value

    @api.model
    def search_payment_to_approve(self, operator, operand):
        """ Get the list of payment that need to be approved by the current user """
        payment = self.env['account.payment'].search([
            ('state', '=', 'to_approve'),
        ])
        if payment:
            payment_to_approve = []
            for each_payment in payment:
                if each_payment.user_can_approve:
                    payment_to_approve.append(each_payment.id)
            return [('id', 'in', payment_to_approve)]
        else:
            return [('id', '=', '0')]

    user_can_approve = fields.Boolean(search=search_payment_to_approve)

    def request_approval(self):
        """ This method will add the approver as follower and change the state to to_approve. """
        for record in self:
            record.sudo().checking_approval_matrix(
                add_approver_as_follower=False, require_approver=False, send_notification=False)
        to_post = self.filtered(lambda t: not t.approval_ids or t.approved)
        other_payment = self - to_post
        if other_payment:
            for approver in self.approvers_user_ids:
                # Prepare data for create followers.
                follower_data = {
                    'res_id': self.id, 
                    'res_model': self._name, 
                    'partner_id': approver.partner_id.id,
                    'subtype_ids': self.env.ref('mail.mt_comment').ids
                }
                if (self.env.user.partner_id.id != approver.partner_id.id):
                    self.env['mail.followers'].sudo().create(follower_data)
            template = self.env.ref('ics_approval_matrix_payment.request_approval_account_payment_email_template', raise_if_not_found=False)
            approval = other_payment.approval_ids.sorted(lambda approver: approver.approver_seq)
            recipient_list = approval[0].approver_ids.mapped('partner_id').ids
            recipient = ','.join(str(each_recipient) for each_recipient in recipient_list)
            template.sudo().partner_to = recipient
            template.sudo().send_mail(self.id, force_send = True)
            # Change state to to approve
            other_payment.write({
                'state': 'to_approve'
            })
            if other_payment.move_id:
                other_payment.move_id.write({
                    'state': 'to_approve'
                })
        if to_post:
            to_post.action_post()

    def action_draft(self):
        """ Inherit base odoo method to remove the approver from the follower """
        if (self.approval_ids != False):
            self.message_follower_ids.sudo().filtered(lambda follower: follower.partner_id.id in self.approvers_user_ids.mapped('partner_id').ids and follower.partner_id.id is not self.create_uid.partner_id.id).unlink()
            self.approval_ids.sudo().unlink()
        return super(AccountPayment,self).action_draft()

    def approving_matrix(self):
        """ This method inherit approving_matrix method and post the account.payment when all approver have approved. """
        origin_missing_approval = self.approval_ids.filtered(lambda approval: not approval.approved).sorted(lambda approval: approval.approver_seq)
        res = super(AccountPayment, self).approving_matrix()
        current_missing_approval = self.approval_ids.filtered(lambda approval: not approval.approved).sorted(lambda approval: approval.approver_seq)
        missing_approval = origin_missing_approval - current_missing_approval

        if self.approved:
            self.action_post()
            self.action_validate()

        elif missing_approval:
            recipient_list = current_missing_approval[0].approver_ids.mapped('partner_id').ids
            recipient = ','.join(str(each_recipient) for each_recipient in recipient_list)
            template = self.env.ref('ics_approval_matrix_payment.request_approval_account_payment_email_template', raise_if_not_found=False)
            template.partner_to = recipient
            template.send_mail(self.id, force_send = True)
        return res

    def button_rejected(self):
        self.action_cancel()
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
