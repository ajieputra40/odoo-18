from odoo import fields, models


class MailComposeMessage(models.TransientModel):
    _inherit = "mail.compose.message"

    is_approval_matrix = fields.Boolean(string="Is Approval Matrix")

    def cancel_wizard(self):
        '''
        Function to cancel the wizard and rollback the approval list, state, and followers.
        '''
        model = self.env[self._context.get('active_model')].search([('id', '=', self.res_id)])
        follower_list = self.env['mail.followers'].search([('res_id', '=', self.res_id), ('partner_id', '!=', model.user_id.partner_id.id)])
        return model.write({
            'approval_ids' : False,
            'message_follower_ids' : [(2, x.id) for x in follower_list],
            'state' : self._context.get('current_state'),
            })