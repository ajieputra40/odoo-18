# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowResignCancelWizard(models.TransientModel):
    _name = "hr.workflow.resign.cancel.wizard"
    _description = "Cancel Resign Workflow Wizard"

    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        rec = self.env['hr.workflow.resign'].browse(
            self.env.context.get("active_id")
        ).with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )
        if not rec:
            raise UserError(_("Resignation workflow record not found."))

        # Update state
        rec.write({'state': 'cancel'})

        # rec.message_post(
        #     body=_("❌ <b>Resignation Cancelled</b><br/>Reason: %s" % self.cancel_reason),
        #     subtype_xmlid="mail.mt_note",
        #     notify=False,
        # )

        # Notify Super Admins
        try:
            rec._notify_group_super_admin(_("Resignation Cancelled"))
        except:
            pass

        return {"type": "ir.actions.act_window_close"}
