# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date, timedelta

class HRWorkflowReimbursement(models.Model):
    _name = "hr.workflow.reimbursement"
    _description = "Reimbursement Workflow"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'wf.super.admin.mixin']  # ✅ include super admin mixin
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('hr.workflow.reimbursement')
    )

    employee_id = fields.Many2one(
        'hr.employee',
        string="Employee",
        required=True,
        default=lambda self: self.env.user.employee_id
    )
    employee_nik = fields.Char(
        related="employee_id.x_nik_karyawan",
        string="NIK Karyawan",
        store=False,
        readonly=True,
    )
    project_type = fields.Selection(
        [('project', 'Project'), ('non_project', 'Non Project')],
        string="Type",
        required=True
    )
    project_code = fields.Char(string="Project Code")
    amount = fields.Float(string="Amount", required=True)
    description = fields.Text(string="Description")

    evidence = fields.Binary(string="Evidence File")
    evidence_filename = fields.Char(string="Evidence Filename")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('l1', 'L1 Verification'),
        ('ga', 'GA Verification'),
        ('finance', 'Finance Approval'),
        ('done', 'Waiting Transfer Confirmation'),
        ('paid', 'Paid'),
        ('cancel', 'Cancelled'),
    ], string="Status", default='draft', tracking=True)

    l1_user_id = fields.Many2one('res.users', string="L1 Approver", readonly=True)
    ga_group_id = fields.Many2one('res.groups', 
        default=lambda s: s.env.ref("hr_wf_reimbursement.group_ga").id,
        string="GA Group", readonly=True)
    finance_group_id = fields.Many2one('res.groups', 
        default=lambda s: s.env.ref("hr_wf_reimbursement.group_finance").id,
        string="Finance Group", readonly=True)

    transfer_evidence = fields.Binary("Transfer Proof")
    transfer_filename = fields.Char("Transfer Proof Filename")
    finance_remark = fields.Text("Finance Remark")
    transfer_confirmed_date = fields.Datetime("Transfer Confirmed Date", readonly=True)

    # ✅ SLA Helper
    def _sla_activity(self, user, summary):
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary,
            note=_("SLA: 7 days"),
            date_deadline = fields.Date.to_string(date.today()),
        )

    # ✅ ACTIONS
    def action_submit_l1(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec.employee_id.parent_id or not rec.employee_id.parent_id.user_id:
                raise UserError("No L1 approver found for this employee.")

            rec.l1_user_id = rec.employee_id.parent_id.user_id
            rec.state = 'l1'

            rec._notify_group_super_admin(_("Reimbursement L1 Approval Required"))
            rec._sla_activity(rec.l1_user_id, _("Reimbursement L1 Approval Required"))
            rec._subscribe_super_admins()  # ✅ auto-subscribe super admins
            # rec.message_post(body=_("📌 Submitted to L1 for verification"))

    def action_l1_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            # ✅ Allow super admin to bypass restriction
            if not rec._is_super_admin() and rec.l1_user_id != self.env.user:
                raise UserError(_("Only the assigned L1 approver or Super Admin can approve."))

            rec.state = 'ga'
            if rec.ga_group_id:
                rec._notify_group_super_admin(_("Reimbursement GA Verification Required"))
                rec._notify_group(rec.ga_group_id, _("Reimbursement GA Verification Required"))  # ✅ notify GA + Super Admin

            # rec.message_post(body=_("✅ Approved by L1. Sent to GA."))

    def action_ga_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            rec.state = 'finance'
            if rec.finance_group_id:
                rec._notify_group_super_admin(_("Reimbursement Finance Approval Required"))
                rec._notify_group(rec.finance_group_id, _("Reimbursement Finance Approval Required"))  # ✅ notify Finance + Super Admin

            rec.message_post(body=rec._wf_message_with_timestamp(_("✅ Approved by GA. Sent to Finance.")))

    def action_finance_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        self.write({'state': 'done'})
        self._notify_group_super_admin(_("Reimbursement waiting transfer confirmation"))  # ✅ notify Super Admins
        # self.message_post(body=_("✅ Approved by Finance. Waiting transfer confirmation"))

    def action_confirm_transfer(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if rec.state != 'done':
                raise UserError("This action can only be confirmed after Finance Approval.")
            if not rec.transfer_evidence:
                raise UserError("Please upload the transfer proof before confirming.")

            rec.transfer_confirmed_date = fields.Datetime.now()
            rec.write({'state': 'paid'})
            # rec.message_post(body=_(
            #     "💰 Reimbursement payment completed!<br/>"
            #     "Finance remark: %s" % (rec.finance_remark or "-")
            # ))

            rec._notify_group_super_admin(_("Reimbursement Paid"))  # ✅ notify Super Admins when payment completed

        return True

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        self.write({'state': 'cancel'})
        # self.message_post(body=_("❌ Reimbursement Cancelled"))
        self._notify_group_super_admin(_("Reimbursement Cancelled"))  # ✅ notify Super Admins

    # ✅ Override group notification to include super admin
    def _notify_group(self, group, summary):
        if group:
            for user in group.users:
                self._sla_activity(user, summary)
