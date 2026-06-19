# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class HrWorkflowDrugTestCancelWizard(models.TransientModel):
    _name = "hr.workflow.drug.test.cancel.wizard"
    _description = "Cancel Drug Test Workflow Wizard"

    drug_test_id = fields.Many2one("hr.workflow.drug.test", required=True)
    cancel_reason = fields.Text("Cancellation Reason", required=True)

    def action_confirm_cancel(self):
        self.ensure_one()
        rec = self.drug_test_id.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )

        # Update workflow state
        rec.write({"state": "cancel"})

        # # Post chatter message with reason
        # rec.message_post(
        #     body=_("❌ Drug Test Workflow Cancelled<br/>Reason: %s") % self.cancel_reason,
        #     subtype_xmlid="mail.mt_note",
        #     notify=False,
        # )

        # Notify Super Admins
        try:
            rec._notify_group_super_admin(_("Drug Test Workflow Cancelled"))
        except Exception:
            pass

        return {"type": "ir.actions.act_window_close"}
