from odoo import models, fields, api, _

class HrWorkflowKontrakCancelWizard(models.TransientModel):
    _name = "hr.workflow.kontrak.cancel.wizard"
    _description = "Cancel Kontrak Workflow Wizard"

    reason = fields.Text(string="Reason for Cancellation", required=True)

    def action_confirm_cancel(self):
        """Called when user clicks Confirm in wizard."""
        kontrak = self.env['hr.workflow.kontrak'].browse(
            self.env.context.get("active_id")
        ).with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            tracking_disable=True,
            mail_activity_automation_skip=True,
        )
        if kontrak:
            kontrak.message_post(
                body=kontrak._wf_message_with_timestamp(
                    _("❌ Contract Workflow Cancelled<br/><b>Reason:</b> %s") % self.reason
                ),
                subtype_xmlid="mail.mt_note",
            )
            kontrak.write({"state": "cancel"})
        return {"type": "ir.actions.act_window_close"}
