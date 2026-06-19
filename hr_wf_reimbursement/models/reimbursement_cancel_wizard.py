# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowReimbursementCancelWizard(models.TransientModel):
    _name = "hr.workflow.reimbursement.cancel.wizard"
    _description = "Cancel Reimbursement Workflow Wizard"

    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        """Apply cancellation and log reason"""
        rec = self.env['hr.workflow.reimbursement'].browse(
            self.env.context.get('active_id')
        ).with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )
        if not rec:
            raise UserError(_("Reimbursement workflow record not found"))

        # Update workflow
        rec.write({'state': 'cancel'})

        # # Log message in Chatter
        # rec.message_post(
        #     body=_("❌ <b>Reimbursement Cancelled</b><br/>Reason: %s" % self.cancel_reason),
        #     subtype_xmlid="mail.mt_note",
        #     notify=False,
        # )

        # Notify super admin (from your mixin)
        try:
            rec._notify_group_super_admin(_("Reimbursement Cancelled"))
        except:
            pass

        return {"type": "ir.actions.act_window_close"}
