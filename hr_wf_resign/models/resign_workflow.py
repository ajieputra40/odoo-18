# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta, date
from odoo.exceptions import UserError
import requests
import logging

_logger = logging.getLogger(__name__)

NIK_OOI = "1320664"  # Ooi Chee Hoong


class HrWorkflowResign(models.Model):
    _name = "hr.workflow.resign"
    _description = "Resign Workflow"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]  # ✅ include super admin mixin
    _order = "create_date desc"

    # ====================================================
    # MAIN FIELDS
    # ====================================================
    name = fields.Char(string="Resign Reference", default=lambda self: _("New"), readonly=True)
    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        tracking=True,
    )
    employee_nik = fields.Char(
        related="employee_id.x_nik_karyawan",
        string="NIK Karyawan",
        store=False,
        readonly=True,
    )
    allowed_employee_ids = fields.Many2many(
        "hr.employee",
        compute="_compute_allowed_employees",
        string="Allowed Employees",
    )
    job_id = fields.Many2one(related="employee_id.job_id", string="Job Title", store=True)
    department_id = fields.Many2one(related="employee_id.department_id", string="Department", store=True)
    company_id = fields.Many2one(related="employee_id.company_id", string="Company", store=True)
    date_applied = fields.Date(string="Application Date", default=fields.Date.context_today, readonly=True)
    last_date = fields.Date(string="Last Working Date", tracking=True)
    l1_requested_at = fields.Datetime(string="L1 Requested At", readonly=True, copy=False)
    l2_requested_at = fields.Datetime(string="L2 Requested At", readonly=True, copy=False)
    ir_requested_at = fields.Datetime(string="IR Requested At", readonly=True, copy=False)

    _SEPARATION_TO_REASON_TYPE = {
        "end_contract": "END_CONTRACT",
        "terminated_pelanggaran": "TERMINATED_PELANGGARAN",
        "tidak_melanjutkan_kontrak": "TIDAK_MELANJUTKAN_KONTRAK",
    }

    reason_type = fields.Selection([
        ("PENS", "Memasuki Usia Pensiun"),
        ("RES01", "Alasan Keluarga"),
        ("RES02", "Culture Perusahaan"),
        ("RES03", "Disiplin Kerja dan Kesehatan"),
        ("RES04", "Jenjang Karir"),
        ("RES05", "Menemukan karir yang lebih baik"),
        ("RES06", "Other"),
        ("RES07", "Salary Value"),
        ("TERM01", "End Of Project"),
        ("TERM02", "Kontrak Project Habis"),
        ("END_CONTRACT", "End Contract"),
        ("TERMINATED_PELANGGARAN", "Terminated (Pelanggaran)"),
        ("TIDAK_MELANJUTKAN_KONTRAK", "Karyawan Tidak Melanjutkan Kontrak"),
    ], string="Reason Type", tracking=True)
    reason_detail = fields.Text(string="Additional Reason", tracking=True)
    separation_category = fields.Selection([
        ("end_contract", "End Contract"),
        ("terminated_pelanggaran", "Terminated (Pelanggaran)"),
        ("tidak_melanjutkan_kontrak", "Karyawan Tidak Melanjutkan Kontrak"),
    ], string="Separation Category", tracking=True)
    attachment = fields.Binary(
        string="Supporting attachment(surat resign tertulis)",
        required=True,
        attachment=False,
        help="Stored directly on the workflow record to avoid filestore permission issues on this server.",
    )
    attachment_filename = fields.Char(string="Supporting Attachment Filename")
    gd_sync_status = fields.Selection([
        ("not_synced", "Not Synced"),
        ("success", "Success"),
        ("failed", "Failed"),
    ], string="GreatDay Sync Status", default="not_synced", tracking=True, readonly=True)
    gd_sync_date = fields.Datetime(string="GreatDay Sync Date", readonly=True, tracking=True)
    gd_sync_message = fields.Text(string="GreatDay Sync Message", readonly=True)

    state = fields.Selection([
        ("draft", "Employee Submission"),
        ("l1", "L1 Approval"),
        ("l2", "L2 Approval"),
        ("ir", "IR Approval"),
        ("done", "Completed"),
        ("cancel", "Cancelled"),
    ], string="Status", default="draft", tracking=True)

    ir_user_id = fields.Many2one("res.users", string="IR Approver", readonly=True)
    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)
    l2_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    ir_group_id = fields.Many2one("res.groups", default=lambda s: s.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False).id)

    # ✅ On Behalf flag
    on_behalf = fields.Boolean(string="Submitted On Behalf", tracking=True)

    exit_reason_resign = fields.Selection([
        ("better_opportunity", "Mendapatkan peluang kerja yang lebih baik"),
        ("personal_reason", "Alasan pribadi / keluarga"),
        ("work_environment", "Lingkungan kerja"),
        ("career_growth", "Kurang peluang karir"),
        ("management", "Manajemen / Atasan"),
        ("salary", "Kompensasi / Gaji"),
        ("other", "Lainnya"),
    ], string="Alasan utama Anda mengajukan resign?")
    exit_positive_experience = fields.Text(string="Hal positif apa yang Anda rasakan selama bekerja di perusahaan ini?")
    exit_improvement_area = fields.Text(string="Apa yang menurut Anda perlu ditingkatkan dari perusahaan ini?")
    exit_future_plan = fields.Text(string="Apa rencana Anda setelah keluar dari perusahaan?")
    exit_message_to_team = fields.Text(string="Kesan dan pesan untuk rekan kerja / perusahaan")
    exit_other_comments = fields.Text(string="Komentar tambahan (opsional)")
    exit_attachment = fields.Binary(
        string="Lampiran Tambahan (jika ada)",
        attachment=False,
        help="Stored directly on the workflow record to avoid filestore permission issues on this server.",
    )
    exit_attachment_filename = fields.Char(string="Nama File Lampiran")
    exit_interview_done = fields.Boolean(string="Exit Interview Submitted", default=False, tracking=True)

    # ====================================================
    # COMPUTE & ONCHANGE
    # ====================================================
    @api.depends("employee_id", "name")
    def _compute_allowed_employees(self):
        HrEmployee = self.env["hr.employee"]
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)

        for rec in self:
            # IR / Super Admin -> boleh pilih semua employee
            if (ir_group and ir_group in self.env.user.groups_id) or rec._is_super_admin() or rec._is_project_admin():
                rec.allowed_employee_ids = HrEmployee.search([])
                continue

            # cari employee dari user login
            my_emp = HrEmployee.search([("user_id", "=", self.env.uid)], limit=1)
            if not my_emp:
                rec.allowed_employee_ids = False
                continue

            # ✅ include diri sendiri + subordinate
            rec.allowed_employee_ids = my_emp | rec._get_all_subordinates(my_emp)

    def _get_all_subordinates(self, employee):
        """Return all direct + indirect subordinates of employee."""
        all_subs = self.env["hr.employee"]

        def recurse(e):
            nonlocal all_subs
            children = self.env["hr.employee"].search([("parent_id", "=", e.id)])
            for c in children:
                all_subs |= c
                recurse(c)

        recurse(employee)
        return all_subs
            
    @api.depends("employee_id", "employee_id.parent_id", "employee_id.parent_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            emp = rec.employee_id
            l1_emp = emp.parent_id
            l2_emp = l1_emp.parent_id if l1_emp else False
            l1_user = l1_emp.user_id if l1_emp else False
            l2_user = l2_emp.user_id if l2_emp else False

            # Special rule: L2=Ooi (nik 1320664) only for employees in Senior Manager group
            if l2_emp and getattr(l2_emp, "x_nik_karyawan", "") == NIK_OOI:
                if not rec._employee_in_senior_manager_group(emp):
                    l2_user = l1_user

            rec.l1_user_id = l1_user.id if l1_user else False
            rec.l2_user_id = l2_user.id if l2_user else False

    def _default_employee(self):
        """Auto-fill employee for normal users, blank for IR or Super Admin"""
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        if (ir_group and ir_group in self.env.user.groups_id) or self._is_super_admin():
            return False  # IR or Super Admin → leave blank so they can choose
        return self.env["hr.employee"].search([("user_id", "=", self.env.uid)], limit=1)

    def _employee_in_senior_manager_group(self, employee):
        user = employee.user_id
        if not user:
            return False
        try:
            sm = self.env.ref("hr_wf_kontrak.group_senior_manager")
        except ValueError:
            return False
        return sm in user.groups_id

    @api.onchange('date_applied')
    def _onchange_date_applied(self):
        if self.date_applied:
            self.last_date = self.date_applied + timedelta(days=30)

    # ====================================================
    # CREATE WITH ON BEHALF HANDLING
    # ====================================================
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._map_separation_category_to_reason_type(vals)
            if vals.get("name") in (False, _("New"), "New", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("hr.workflow.resign") or _("New")

        recs = super().create(vals_list)
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)

        for rec in recs:
            # ✅ Mark "On Behalf" if created by IR or Super Admin
            if (ir_group and ir_group in self.env.user.groups_id) or rec._is_super_admin() or rec._is_project_admin():
                rec.on_behalf = True
                # rec.message_post(body=_("🧾 Created by IR on behalf of employee %s") % rec.employee_id.name)

            # Auto-generate last date if not filled
            if rec.date_applied and not rec.last_date:
                rec.last_date = rec.date_applied + timedelta(days=30)

            # Auto-subscribe Super Admins
            rec._subscribe_super_admins()
        return recs

    @api.model
    def _map_separation_category_to_reason_type(self, vals):
        separation_category = vals.get("separation_category")
        if separation_category and not vals.get("reason_type"):
            vals["reason_type"] = self._SEPARATION_TO_REASON_TYPE.get(separation_category, vals.get("reason_type"))
        return vals

    def write(self, vals):
        vals = dict(vals)
        self._map_separation_category_to_reason_type(vals)
        return super().write(vals)

    # ====================================================
    # ACTIONS
    # ====================================================
    def action_submit_exit_interview(self):
        """Employee submits their exit interview answers."""
        for rec in self:
            if not rec.exit_reason_resign:
                raise UserError(_("Please fill your Exit Interview questions before submitting."))
            rec.exit_interview_done = True
            # rec.message_post(body=_("📝 Exit Interview submitted by employee %s") % rec.employee_id.name)
            
    def action_submit(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec.l1_user_id and not rec._is_super_admin():
                raise UserError(_("No L1 approver found for this employee."))

            # Assign sequence if needed
            if rec.name == _("New"):
                rec.name = rec.env["ir.sequence"].next_by_code("hr.workflow.resign") or _("New")

            rec.write({
                "state": "l1",
                "l1_requested_at": fields.Datetime.now(),
                "l2_requested_at": False,
                "ir_requested_at": False,
            })
            rec._sla_activity(rec.l1_user_id, _("Resignation - L1 Approval Required"))
            rec._notify_group_super_admin(_("Resignation submitted for L1 approval"))
            rec._send_hr_region_submit_email()
            rec._send_state_email(rec.l1_user_id, "L1 Approval Required")
            rec._send_state_email(rec.l2_user_id, "L2 Approval Notice")
            rec._send_ir_submit_email()
            # rec.message_post(body=_("📌 Submitted to L1 for approval"))

    def action_l1_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and rec.l1_user_id != self.env.user:
                raise UserError(_("Only the assigned L1 approver or Super Admin can approve."))
            rec._transition_after_l1_approval(auto_approved=False)
            # rec.message_post(body=_("✅ Approved by L1. Sent to L2."))

    def action_l2_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and rec.l2_user_id != self.env.user:
                raise UserError(_("Only the assigned L2 approver or Super Admin can approve."))
            rec._transition_after_l2_approval(auto_approved=False)
            # rec.message_post(body=_("✅ Approved by L2. Sent to IR."))

    def action_ir_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        if not self._is_super_admin():
            ir_group = self.env.ref("hr_wf_kontrak.group_ir")
            if ir_group not in self.env.user.groups_id:
                raise UserError(_("Only IR members or Super Admin can approve this step."))

        self.write({"state": "done"})

        for rec in self:
            employee = rec.employee_id.sudo()
            if employee and getattr(employee, "action_release_mpp_budget_on_exit", False):
                employee.action_release_mpp_budget_on_exit(clearance=False)
            if rec.employee_id.user_id:
                rec._sla_activity(rec.employee_id.user_id, _("Resignation Completed - Exit Process"))
            rec._notify_group_super_admin(_("Resignation IR Approved – Completed"))
            rec._notify_group(rec.ir_group_id,_("Resignation IR Approved – Completed"))
            # rec.message_post(body=_("🎉 IR Approved — Resignation process completed ✅"))

    def _transition_after_l1_approval(self, auto_approved=False):
        self.ensure_one()
        self.write({
            "state": "l2",
            "l2_requested_at": fields.Datetime.now(),
            "ir_requested_at": False,
        })
        if self.l2_user_id:
            self._sla_activity(self.l2_user_id, _("Resignation - L2 Approval Required"))
            self._send_state_email(self.l2_user_id, "L2 Approval Required")
        self._notify_group_super_admin(_("Resignation L1 Approved – Sent to L2"))
        if auto_approved:
            self.message_post(body=_("L1 approval auto-advanced after 2 days without action."))

    def _transition_after_l2_approval(self, auto_approved=False):
        self.ensure_one()
        self.write({
            "state": "ir",
            "ir_requested_at": fields.Datetime.now(),
        })
        ir_group = self.env.ref("hr_wf_kontrak.group_ir")
        for user in ir_group.users:
            self._sla_activity(user, _("Resignation - IR Approval Required"))
        self._send_group_state_email(ir_group, "IR Approval Required")
        self._notify_group_super_admin(_("Resignation L2 Approved – Sent to IR"))
        if auto_approved:
            self.message_post(body=_("L2 approval auto-advanced after 2 days without action."))

    @api.model
    def cron_auto_approve_resign_pending(self):
        deadline = fields.Datetime.now() - timedelta(days=2)
        pending_l1 = self.sudo().search([
            ("state", "=", "l1"),
            ("l1_requested_at", "!=", False),
            ("l1_requested_at", "<=", deadline),
        ])
        pending_l2 = self.sudo().search([
            ("state", "=", "l2"),
            ("l2_requested_at", "!=", False),
            ("l2_requested_at", "<=", deadline),
        ])

        for rec in pending_l1:
            rec._transition_after_l1_approval(auto_approved=True)

        for rec in pending_l2:
            rec._transition_after_l2_approval(auto_approved=True)

        return True

    def _notify_group(self, group, summary):
        if group:
            for user in group.users:
                self._sla_activity(user, summary)
            
    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        self.write({"state": "cancel"})
        self._notify_group_super_admin(_("Resignation Cancelled"))
        # self.message_post(body=_("❌ Resignation Cancelled"))

    # ====================================================
    # API & UTILITY
    # ====================================================
    def action_hit_greatday_api(self):
        Connector = self.env["hr.greatday.connector"]

        Connector._refresh_token()

        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token")

        # =========================================================
        # 0.a UPDATE EMPLOYEE CUSTOM FIELDS (DEV API - PERSONALUPDATE)
        # =========================================================

        base_url = Connector._get_base_url()
        update_url = base_url.rstrip("/") + "/employees/update"
        update_headers = {
            "Content-Type": "application/json",
            "Authorization": (
                "Bearer " + token
            ),
        }

        update_payload = [
            {
                "customField9": self.reason_type,
                "transactionType": "PERSONALUPDATE",
                "empNo": self.employee_id.x_nik_karyawan,
            }
        ]

        for rec in self:
            try:
                if not rec.employee_id.x_nik_karyawan:
                    raise UserError(_("Employee NIK must be filled to sync with GreatDayHR."))

                update_res = requests.post(update_url, json=update_payload, headers=update_headers)

                if update_res.status_code not in (200, 201):
                    raise UserError(f"GreatDay EMP UPDATE failed: {update_res.text}")

                effective_date = rec.last_date or rec.date_applied
                extra_data = {
                    "transactionEffectiveDate": effective_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "employmentEndDate": effective_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "endDate": effective_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "resignReason": rec.reason_type or "others",
                    "resignType": "RESIGN",
                }

                Connector.send_transaction(
                    employee=rec.employee_id,
                    transaction_type="TERMINATION",
                    extra_data=extra_data,
                )

                rec.write({
                    "gd_sync_status": "success",
                    "gd_sync_date": fields.Datetime.now(),
                    "gd_sync_message": _("GreatDayHR resignation sync successful."),
                })
            except Exception as exc:
                rec.write({
                    "gd_sync_status": "failed",
                    "gd_sync_date": fields.Datetime.now(),
                    "gd_sync_message": str(exc),
                })
                raise

    def action_open_exit_clearance(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Exit Clearance",
            "res_model": "hr.workflow.exit.clearance",
            "view_mode": "form",
            "target": "current",
            "context": {"default_employee_id": self.employee_id.id},
        }

    def _send_hr_region_submit_email(self):
        hr_region_group = self.env.ref("hr_wf_mpd.group_hr_region", raise_if_not_found=False)
        if not hr_region_group:
            return

        recipient_emails = []
        for user in hr_region_group.users:
            employee = self.env["hr.employee"].search([("user_id", "=", user.id)], limit=1)
            email = employee.x_personal_email or user.email
            if email:
                recipient_emails.append(email)

        if not recipient_emails:
            return

        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")

        for rec in self:
            record_url = f"{base_url}/web#id={rec.id}&model=hr.workflow.resign&view_type=form"
            region_name = (
                rec.employee_id.x_region_id.name
                or rec.employee_id.x_region_code
                or "-"
            )
            l1_name = rec.l1_user_id.name or rec.employee_id.parent_id.name or "-"
            project_code = rec.employee_id.x_project_code or "-"
            subject = f"Resignation Workflow Submitted - {rec.name}"
            body = f"""
            Halo HR Region,<br/><br/>
            Terdapat pengajuan resign baru yang telah disubmit.<br/><br/>
            <strong>Nomor:</strong> {rec.name}<br/>
            <strong>Karyawan:</strong> {rec.employee_id.name}<br/>
            <strong>NIK:</strong> {rec.employee_nik or '-'}<br/>
            <strong>Region:</strong> {region_name}<br/>
            <strong>L1:</strong> {l1_name}<br/>
            <strong>Project:</strong> {project_code}<br/>
            <strong>Tanggal Pengajuan:</strong> {rec.date_applied or '-'}<br/>
            <strong>Last Working Date:</strong> {rec.last_date or '-'}<br/><br/>
            Silakan buka workflow <a href="{record_url}" target="_blank">di sini</a> untuk monitoring.<br/><br/>
            Terima kasih,<br/>
            Sistem Odoo Resign Workflow
            """

            mail_values = {
                "subject": subject,
                "body_html": body,
                "email_to": ",".join(recipient_emails),
                "email_from": "no-reply@pmt.co.id",
                "auto_delete": True,
            }

            try:
                self.env["mail.mail"].sudo().create(mail_values).send()
            except Exception as exc:
                _logger.warning("Failed sending HR Region resign notification for %s: %s", rec.name, exc)

    def _get_user_notification_email(self, user):
        if not user:
            return False
        employee = self.env["hr.employee"].sudo().search([("user_id", "=", user.id)], limit=1)
        return (employee.x_personal_email if employee else False) or user.email

    def _send_ir_submit_email(self):
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        if not ir_group:
            return

        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")

        for rec in self:
            recipient_emails = []
            for user in ir_group.users:
                email = rec._get_user_notification_email(user)
                if email:
                    recipient_emails.append(email)

            recipient_emails = sorted(set(recipient_emails))
            if not recipient_emails:
                _logger.info("IR resign submit email skipped for %s: no IR recipients with email.", rec.name)
                continue

            record_url = f"{base_url}/web#id={rec.id}&model=hr.workflow.resign&view_type=form"
            region_name = rec.employee_id.x_region_id.name or rec.employee_id.x_region_code or "-"
            l1_name = rec.l1_user_id.name or rec.employee_id.parent_id.name or "-"
            l2_name = rec.l2_user_id.name or "-"
            project_code = rec.employee_id.x_project_code or "-"
            subject = f"New Resignation Submitted - {rec.name}"
            body = f"""
            Halo IR Team,<br/><br/>
            Terdapat pengajuan resign baru yang telah disubmit dan saat ini masuk ke proses approval.<br/><br/>
            <strong>Nomor:</strong> {rec.name or '-'}<br/>
            <strong>Status Saat Ini:</strong> {dict(rec._fields['state'].selection).get(rec.state, rec.state) or '-'}<br/>
            <strong>Karyawan:</strong> {rec.employee_id.name or '-'}<br/>
            <strong>NIK:</strong> {rec.employee_nik or '-'}<br/>
            <strong>Region:</strong> {region_name}<br/>
            <strong>Project:</strong> {project_code}<br/>
            <strong>L1:</strong> {l1_name}<br/>
            <strong>L2:</strong> {l2_name}<br/>
            <strong>Tanggal Pengajuan:</strong> {rec.date_applied or '-'}<br/>
            <strong>Last Working Date:</strong> {rec.last_date or '-'}<br/>
            <strong>Reason Type:</strong> {dict(rec._fields['reason_type'].selection).get(rec.reason_type, rec.reason_type) if rec.reason_type else '-'}<br/>
            <strong>Reason Detail:</strong><br/>{rec.reason_detail or '-'}<br/><br/>
            Silakan buka workflow resign <a href="{record_url}" target="_blank">di sini</a> untuk monitoring proses.<br/><br/>
            Terima kasih,<br/>
            Sistem Odoo Resign Workflow
            """

            mail_values = {
                "subject": subject,
                "body_html": body,
                "email_to": ",".join(recipient_emails),
                "email_from": "no-reply@pmt.co.id",
                "auto_delete": True,
            }

            try:
                self.env["mail.mail"].sudo().create(mail_values).send()
            except Exception as exc:
                _logger.warning("Failed sending IR resign submit notification for %s: %s", rec.name, exc)

    def _send_state_email(self, user, summary):
        if not user or not user.email:
            return

        self.ensure_one()
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        record_url = f"{base_url}/web#id={self.id}&model=hr.workflow.resign&view_type=form"

        subject = f"Resignation Workflow - {summary}"
        body = f"""
        Halo <strong>{user.name}</strong>,<br/><br/>
        Terdapat workflow resign yang memerlukan perhatian Anda.<br/><br/>
        <strong>Nomor:</strong> {self.name}<br/>
        <strong>Karyawan:</strong> {self.employee_id.name}<br/>
        <strong>NIK:</strong> {self.employee_nik or '-'}<br/>
        <strong>Status:</strong> {self.state.upper()}<br/><br/>
        Silakan buka workflow <a href="{record_url}" target="_blank">di sini</a> untuk proses lebih lanjut.<br/><br/>
        Terima kasih,<br/>
        Sistem Odoo Resign Workflow
        """

        mail_values = {
            "subject": subject,
            "body_html": body,
            "email_to": user.email,
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }

        try:
            self.env["mail.mail"].sudo().create(mail_values).send()
        except Exception as exc:
            _logger.warning("Failed sending resignation email to %s for %s: %s", user.email, self.name, exc)

    def _send_group_state_email(self, group, summary):
        if not group:
            return

        for user in group.users.filtered(lambda user: user.email):
            self._send_state_email(user, summary)

    # ====================================================
    # SLA Helper
    # ====================================================
    def _sla_activity(self, user, summary):
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary,
            note=_("Action required"),
            date_deadline=fields.Date.to_string(date.today() + timedelta(days=3)),
        )
