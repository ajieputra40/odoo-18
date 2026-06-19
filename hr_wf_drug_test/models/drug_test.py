# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import date, timedelta
from odoo.exceptions import UserError

class HRWorkflowDrugTest(models.Model):
    _name = "hr.workflow.drug.test"
    _description = "Drug Test Workflow"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]  # ✅ include super admin mixin
    _order = "create_date desc"

    name = fields.Char(
        string="Reference",
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("hr.workflow.drug.test"),
    )

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        default=lambda self: self.env.user.employee_id,
        tracking=True,
    )
    employee_nik = fields.Char(
        related="employee_id.x_nik_karyawan",
        string="NIK Karyawan",
        store=False,
        readonly=True,
    )

    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    test_date = fields.Date(string="Test Date", required=True, default=fields.Date.today, tracking=True)
    evidence = fields.Binary(string="Evidence File")
    evidence_filename = fields.Char(string="Evidence Filename")

    state = fields.Selection([
        ("draft", "Draft"),
        ("l1", "L1 Verification"),
        ("srm", "SRM Review"),
        ("ir", "IR Approval"),
        ("done", "Completed"),
        ("cancel", "Cancelled"),
    ], string="Status", default="draft", tracking=True)

    result = fields.Selection([
        ("negative", "Negative"),
        ("positive", "Positive"),
    ], string="Result", tracking=True)

    termination_triggered = fields.Boolean(string="Termination Triggered", readonly=True)

    # ====================================================
    # COMPUTE CHAIN
    # ====================================================
    @api.depends("employee_id", "employee_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            l1_emp = rec.employee_id.parent_id
            rec.l1_user_id = l1_emp.user_id.id if l1_emp and l1_emp.user_id else False

    # ====================================================
    # NOTIFICATION HELPERS
    # ====================================================
    def _notify_user(self, user, message):
        """Create an activity for a specific user + Super Admin fallback."""
        if not user:
            return
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=message,
            note=_("Please review this workflow."),
            date_deadline=fields.Date.to_string(date.today()),
        )

    def _notify_group(self, group_xml_id, message):
        """Create activity for all users in a group + Super Admin fallback."""
        group = self.env.ref(group_xml_id, raise_if_not_found=False)
        if group:
            for user in group.users:
                self._notify_user(user, message)
        # ✅ Fallback to notify super admins
        self._notify_group_super_admin(message)

    # ====================================================
    # WORKFLOW ACTIONS
    # ====================================================
    def action_submit_l1(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec.evidence:
                raise UserError(_("Please upload evidence before submitting."))
            if not rec.employee_id.parent_id and not rec._is_super_admin():
                raise UserError(_("No L1 found for this employee."))
            rec.state = "l1"
            if rec.l1_user_id:
                rec._notify_user(rec.l1_user_id, _("Drug Test - L1 Verification Required"))
            rec._notify_group_super_admin(_("Drug Test Submitted — Awaiting L1 Verification"))
            # rec.message_post(body=_("📌 Submitted for L1 verification"))

    def action_l1_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and rec.l1_user_id != self.env.user:
                raise UserError(_("Only the assigned L1 approver or Super Admin can approve this step."))
            rec.state = "srm"
            rec._notify_group("hr_wf_drug_test.group_srm", _("Drug Test - SRM Review Required"))
            rec._notify_group_super_admin(_("L1 Approved — Sent to SRM Review"))
            # rec.message_post(body=_("✅ Approved by L1. Sent to SRM."))

    def action_srm_set_result_negative(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        """SRM sets result to Negative"""
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_drug_test.group_srm") not in self.env.user.groups_id:
                raise UserError(_("Only SRM or Super Admin can set the result."))
            rec.result = "negative"
            rec.state = "ir"
            rec._notify_group("hr_wf_kontrak.group_ir", _("Drug Test - IR Approval for Negative Result"))
            rec._notify_group_super_admin(_("SRM Marked Result Negative — Sent to IR"))
            # rec.message_post(body=_("🧪 SRM marked result as Negative. Sent to IR for approval."))

    def action_srm_set_result_positive(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        """SRM sets result to Positive"""
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_drug_test.group_srm") not in self.env.user.groups_id:
                raise UserError(_("Only SRM or Super Admin can set the result."))
            rec.result = "positive"
            rec.state = "ir"
            rec._notify_group("hr_wf_kontrak.group_ir", _("Drug Test - IR Approval for Positive Result"))
            rec._notify_group_super_admin(_("SRM Marked Result Positive — Sent to IR"))
            # rec.message_post(body=_("⚠️ SRM marked result as Positive. Sent to IR for approval."))

    def action_ir_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        """IR confirms SRM result"""
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_kontrak.group_ir") not in self.env.user.groups_id:
                raise UserError(_("Only IR or Super Admin can finalize this step."))
            rec.state = "done"

            # ✅ Optional: trigger termination if positive
            if rec.result == "positive":
                rec.termination_triggered = True

            # ✅ Notify employee
            if rec.employee_id.user_id:
                result_text = "Negative ✅" if rec.result == "negative" else "Positive ❌"
                rec._notify_user(rec.employee_id.user_id, _("Drug Test Result Confirmed: %s") % result_text)

            rec._notify_group_super_admin(_("IR Approved — Drug Test Completed"))
            # rec.message_post(body=_("✅ IR approved SRM result (%s). Process completed.") % rec.result.capitalize())

    # def action_cancel(self):
    #     self.write({"state": "cancel"})
    #     self._notify_group_super_admin(_("Drug Test Workflow Cancelled"))
    #     self.message_post(body=_("❌ Drug Test Workflow Cancelled"))

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Cancel Drug Test Workflow"),
            "res_model": "hr.workflow.drug.test.cancel.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_drug_test_id": self.id,
            },
        }
    
    @api.constrains('evidence')
    def _check_camera_only(self):
        for rec in self:
            if rec.evidence and rec.evidence_filename:
                if not rec.evidence_filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                    raise UserError(_("Please take a photo using the camera. File uploads are not allowed."))
