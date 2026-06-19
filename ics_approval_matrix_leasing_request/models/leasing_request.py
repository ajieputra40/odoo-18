# -*- coding: utf-8 -*-

from odoo import api, fields, models


class LeasingRequest(models.Model):
    _name = "leasing.request"
    _inherit = ["leasing.request", "approval.matrix.mixin"]

    url_link = fields.Char(string="Url")

    def generate_dp_link(self):
        id = '/web#id='+str(self.id)
        model = '&model=leasing.request'
        view_type = '&view_type=form'
        action = '&action=' + \
            str(self.env.ref('ics_leasing_request.action_leasing_request').id)
        cids = '&cids='+str(self.env.user.id)
        menu_id = '&menu_id' + \
            str(self.env.ref('ics_leasing_request.leasing_request_menu_action').id)
        key = self.env['ir.config_parameter'].search(
            [('key', '=', 'web.base.url')], limit=1).value
        value = key+id+action+model+view_type+cids+menu_id
        self.url_link = value
        return value

    @api.model
    def search_request_to_approve(self, operator, operand):
        """ Get the list of request that need to be approved by the current user """
        request = self.env['leasing.request'].search([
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
        Action to confirm the Leasing Request
        '''
        for this in self:
            this.sudo().checking_approval_matrix(
                add_approver_as_follower=True, require_approver=False, send_notification=False)
        to_confirm = self.filtered(lambda t: not t.approval_ids or t.approved)
        other_po = self - to_confirm
        if other_po:
            other_po.write({
                'state': 'to_approve'
            })
            template = self.env.ref(
                'ics_approval_matrix_leasing_request.request_approval_leasing_request_email_template', raise_if_not_found=False)
            approval = other_po.approval_ids.sorted(
                lambda approver: approver.approver_seq)
            recipient_list = approval[0].approver_ids.mapped('partner_id').ids
            recipient = ','.join(str(each_recipient)
                                 for each_recipient in recipient_list)
            template.sudo().partner_to = recipient
            template.send_mail(self.id, force_send=True)
            # return mail_approval
        if to_confirm:
            return super(LeasingRequest, to_confirm).button_to_approve()
        return {}

    def button_draft(self):
        '''
        Action to go back to draft state.
        '''
        if self.approval_ids:
            self.approval_ids.unlink()
            self.write({
                'rejected': 0,
            })
        super(LeasingRequest, self).button_draft()

    def button_approved(self, force=False):
        '''
        Button to give approval the Leasing Request
        '''
        for this in self:
            this.sudo().checking_approval_matrix(
                add_approver_as_follower=False, require_approver=False, send_notification=False)
        to_confirm = self.filtered(lambda t: not t.approval_ids or t.approved)

        if to_confirm:
            super(LeasingRequest, to_confirm).button_approved()
            self.action_post()
        return {}

    def approving_matrix(self):
        '''
        Button to process the Leasing Request after get the approval.
        '''
        origin_missing_approval = self.approval_ids.filtered(
            lambda approval: not approval.approved).sorted(lambda approval: approval.approver_seq)
        res = super(LeasingRequest, self).approving_matrix()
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
                'ics_approval_matrix_leasing_request.request_approval_leasing_request_email_template', raise_if_not_found=False)
            template.partner_to = recipient
            template.send_mail(self.id, force_send=True)
        return res

    def button_reject(self):
        self.open_reject_message_wizard()

    def open_reject_message_wizard(self):
        self.ensure_one()

        action = self.env['ir.actions.actions']._for_xml_id(
            'ics_approval_matrix.action_rejected_wizard')

        action['context'] = {
        }
        return action
