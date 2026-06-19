# -*- coding: utf-8 -*-

from odoo import models


class ApprovalMatrix(models.Model):
    _inherit = "approval.matrix"

    def _get_model_name_domain(self):
        res = super(ApprovalMatrix, self)._get_model_name_domain()
        res.append('so.downpayment')
        return res


class RejectionMessages(models.Model):
    _inherit = 'rejection.message'

    def _get_model_name_domain(self):
        res = super(RejectionMessages, self)._get_model_name_domain()
        res.append('so.downpayment')
        return res


class ApprovalMatrixDocumentApproval(models.Model):
    _inherit = "approval.matrix.document.approval"

    def _get_so_downpayment_mail_template(self, action):
        '''
        Function to get the approving or rejecting mail template.
        '''
        if (action == 'approve'):
            template = self.env.ref(
                'ics_approval_matrix_dp_request.approving_so_downpayment_email_template', raise_if_not_found=False)
        else:
            template = self.env.ref(
                'ics_approval_matrix_dp_request.rejecting_so_downpayment_email_template', raise_if_not_found=False)

        return template

    def approve(self):
        '''
        Function to give approve to approval matrix document, add new syntax to generate a mail after giving
        an approve to the requester.
        '''
        res = super(ApprovalMatrixDocumentApproval, self).approve()
        # Get the mail template.
        if (self.res_model == 'so.downpayment'):
            template = self._get_so_downpayment_mail_template('approve')
            template.send_mail(self.res_id, force_send=True)
        return res

    def reject(self, message_id):
        '''
        Function to reject approval matrix document, add new syntax to generate a mail after reject the document
        to the requester.
        '''
        res = super(ApprovalMatrixDocumentApproval, self).reject(message_id)
        # Get the mail template.
        if (self.res_model == 'so.downpayment'):
            template = self._get_so_downpayment_mail_template('reject')
            template.send_mail(self.res_id, force_send=True)
        return res
