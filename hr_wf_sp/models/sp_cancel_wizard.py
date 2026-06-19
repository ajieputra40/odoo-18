# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowSpCancelWizard(models.TransientModel):
    _name = "hr.workflow.sp.cancel.wizard"
    _description = "Cancel SP Workflow Wizard"

    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        """Apply cancellation and write reason to SP workflow"""
        sp = self.env['hr.workflow.sp'].browse(
            self.env.context.get('active_id')
        ).with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )
        if not sp:
            raise UserError(_("No SP workflow found to cancel."))

        sp.write({
            "state": "cancel",
        })

        sp.message_post(
            body=sp._wf_message_with_timestamp(
                _("❌ SP Cancelled<br/><b>Reason:</b> %s") % self.cancel_reason
            ),
            subtype_xmlid="mail.mt_note",
        )

        return {"type": "ir.actions.act_window_close"}
        
