# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowMpdCancelWizard(models.TransientModel):
    _name = "hr.workflow.mpd.cancel.wizard"
    _description = "Cancel MPD Workflow Wizard"

    mpd_id = fields.Many2one("hr.workflow.mpd", required=True)
    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        self.ensure_one()
        rec = self.mpd_id.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )

        # Update state
        rec.write({
            "state": "cancel",
        })

        # # Post reason to chatter
        # rec.message_post(
        #     body=_("❌ MPD Cancelled<br/>Reason: %s") % self.cancel_reason,
        #     subtype_xmlid="mail.mt_note",
        #     notify=False,
        # )

        # Notify Super Admin Group
        try:
            rec._notify_group_super_admin(_("MPD Cancelled"))
        except Exception:
            pass

        return {"type": "ir.actions.act_window_close"}
