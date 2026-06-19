# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowExitClearanceCancelWizard(models.TransientModel):
    _name = "hr.workflow.exit.clearance.cancel.wizard"
    _description = "Cancel Exit Clearance Workflow Wizard"

    exit_id = fields.Many2one("hr.workflow.exit.clearance", required=True)
    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        self.ensure_one()
        rec = self.exit_id.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )

        # Update state
        rec.write({"state": "cancel"})

        # # Post to chatter
        # rec.message_post(
        #     body=_("❌ Exit Clearance Cancelled<br/>Reason: %s") % self.cancel_reason,
        #     subtype_xmlid="mail.mt_note",
        #     notify=False,
        # )

        # Notify Super Admins
        try:
            rec._notify_group_super_admin(_("Exit Clearance Cancelled"))
        except Exception:
            pass

        return {"type": "ir.actions.act_window_close"}
