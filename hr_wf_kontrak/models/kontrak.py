# -*- coding: utf-8 -*-
import json
from datetime import date, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging
import requests
from collections import defaultdict
import hashlib
import unicodedata
import math
import time


_logger = logging.getLogger(__name__)

PARAM_TRIGGER_DAYS = "hr_workflow.kontrak_trigger_days"
NIK_OOI = "1320664"  # Ooi Chee Hoong

class HrWorkflowKontrak(models.Model):
    _name = "hr.workflow.kontrak"
    _description = "Kontrak Workflow"
    _inherit = [
        "mail.thread", 
        "mail.activity.mixin",
        "wf.super.admin.mixin"
        ]
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    name = fields.Char(default="/", readonly=True, copy=False, tracking=True)
    contract_number_gd = fields.Char(tracking=True, required=True, default="-")
    state = fields.Selection([
        ("draft","Draft"), ("l1","L1 Review"), ("l2","L2 Review"),
        ("hod","HOD Review"), ("ir","IR Final"),
        ("done","Done"), ("cancel","Cancelled"),
    ], default="draft", tracking=True)

    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        tracking=True,
        domain=[("active", "=", True)],
    )
    employee_user_id = fields.Many2one(related="employee_id.user_id", store=False)
    employee_nik = fields.Char(related="employee_id.x_nik_karyawan", store=False)
    # employee_company_name = fields.Char(related="employee_id.x_company_name", store=True)
    company_id = fields.Many2one(related="employee_id.company_id", store=True, readonly=True)
    employment_end_date = fields.Date(
        string="Employment End Date",
        related="employee_id.x_contract_end_date",
        store=False,
        readonly=True
    )

    next_start = fields.Date("Next Contract Start", tracking=True)
    next_end   = fields.Date("Next Contract End", tracking=True)
    behaviour_ok = fields.Boolean("Good Behaviour?", tracking=True)
    l1_note = fields.Text("L1 Notes")
    l2_note = fields.Text("L2 Notes")
    ir_note = fields.Text("IR Notes")

    route_type = fields.Selection([("sgna","SG&A"), ("cogs","COGS")],store=True)
    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)
    l2_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    hod_group_id = fields.Many2one("res.groups", string="HOD Group",
        default=lambda s: s.env.ref("hr_wf_kontrak.group_hod", raise_if_not_found=False).id)
    ir_group_id = fields.Many2one("res.groups", string="IR Group",
        default=lambda s: s.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False).id)

    api_status = fields.Selection([("pending","Pending"),("ok","OK"),("error","Error")],
                                  default="pending", tracking=True)
    api_message = fields.Char()
    # requester_id = fields.Many2one(
    #     "res.users", string="Requester",
    #     default=lambda s: s.env.user, index=True, tracking=True
    # )

    pkwt_template_id = fields.Many2one(
        "hr.greatday.letter",
        string="PKWT Letter Template",
        tracking=True,
        domain="[('code_type', '=', 'contract_extension')]",
        help="Hanya menampilkan template PKWT dari GreatDayHR.",
    )
    pkwt_queue_status = fields.Selection(
        [
            ("not_queued", "Not Queued"),
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("success", "Success"),
            ("failed", "Failed"),
        ],
        string="PKWT Queue Status",
        default="not_queued",
        tracking=True,
        readonly=True,
    )
    pkwt_queue_attempts = fields.Integer(string="PKWT Queue Attempts", default=0, readonly=True)
    pkwt_queue_requested_at = fields.Datetime(string="PKWT Queue Requested At", readonly=True)
    pkwt_queue_processed_at = fields.Datetime(string="PKWT Queue Processed At", readonly=True)
    pkwt_queue_last_error = fields.Text(string="PKWT Queue Last Error", readonly=True)

    l1_disc_attendance = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Jumlah Persentase Kehadiran",
        tracking=True,
    )
    l1_disc_lateness = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Jumlah Persentase Keterlambatan",
        tracking=True,
    )
    l1_disc_rules = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Ketaatan terhadap Aturan",
        tracking=True,
    )
    l1_disc_total = fields.Float(
        string="Total Skor Aspek Kedisiplinan",
        compute="_compute_l1_scores",
        store=True,
    )

    # --- HASIL KERJA ---
    l1_res_task_completion = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Penyelesaian Tugas yang Diberikan",
        tracking=True,
    )
    l1_res_work_quality = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Kualitas Hasil Kerja",
        tracking=True,
    )
    l1_res_job_knowledge = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Pengetahuan Mengenai Pekerjaan",
        tracking=True,
    )
    l1_res_creativity = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Kreativitas dalam Bekerja",
        tracking=True,
    )
    l1_res_total = fields.Float(
        string="Total Skor Aspek Hasil Kerja",
        compute="_compute_l1_scores",
        store=True,
    )

    # --- SIKAP KERJA ---
    l1_att_communication = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Keterampilan Berkomunikasi",
        tracking=True,
    )
    l1_att_communication_note = fields.Text(
        string="Penilaian Atasan Keterampilan Berkomunikasi",
    )

    l1_att_social = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Keterampilan Sosial",
        tracking=True,
    )
    l1_att_social_note = fields.Text(
        string="Penilaian Atasan terhadap Keterampilan Sosial",
    )

    l1_att_teamwork = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Kerjasama",
        tracking=True,
    )
    l1_att_teamwork_note = fields.Text(
        string="Penilaian Atasan terhadap Kerjasama",
    )

    l1_att_emotion = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Stabilitas Emosi",
        tracking=True,
    )
    l1_att_emotion_note = fields.Text(
        string="Penilaian Atasan terhadap Stabilitas Emosi",
    )

    l1_att_ethic = fields.Selection(
        [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
        string="Etika dan Sopan Santun",
        tracking=True,
    )
    l1_att_ethic_note = fields.Text(
        string="Penilaian Atasan terhadap Etika dan Sopan Santun",
    )

    l1_att_total = fields.Float(
        string="Total Skor Aspek Sikap Kerja",
        compute="_compute_l1_scores",
        store=True,
    )

    # --- TOTAL & NILAI AKHIR ---
    l1_eval_total = fields.Float(
        string="Total Skor Evaluasi",
        compute="_compute_l1_scores",
        store=True,
        help="Bobot: Kedisiplinan 30%, Hasil Kerja 30%, Sikap Kerja 40%",
    )
    l1_eval_grade = fields.Selection(
        [
            ("bs", "BS - Baik Sekali"),
            ("b", "B - Baik"),
            ("c", "C - Cukup"),
            ("k", "K - Kurang"),
            ("ks", "KS - Kurang Sekali"),
        ],
        string="Nilai Akhir",
        compute="_compute_l1_scores",
        store=True,
    )

    current_approver_id = fields.Many2one(
        "res.users",
        string="Current Approver",
        compute="_compute_current_approver",
        store=False,
    )
    current_approver_phone = fields.Char(
        string="Approver Phone",
        compute="_compute_current_approver",
        store=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._ensure_employee_is_active()
        return records

    def write(self, vals):
        result = super().write(vals)
        if "employee_id" in vals:
            self._ensure_employee_is_active()
        return result


    
    @api.depends("state", "l1_user_id", "l2_user_id", "hod_group_id", "ir_group_id")
    def _compute_current_approver(self):
        """
        Determine current approver based on state:
        - l1  -> l1_user_id
        - l2  -> l2_user_id
        - hod -> first user in HOD group (if only one)
        - ir  -> first user in IR group (if only one)
        """
        HrEmployee = self.env["hr.employee"]
        for rec in self:
            user = False

            if rec.state == "l1":
                user = rec.l1_user_id
            elif rec.state == "l2":
                user = rec.l2_user_id
            elif rec.state == "hod" and rec.hod_group_id and len(rec.hod_group_id.users) == 1:
                user = rec.hod_group_id.users[0]
            elif rec.state == "ir" and rec.ir_group_id and len(rec.ir_group_id.users) == 1:
                user = rec.ir_group_id.users[0]

            rec.current_approver_id = user or False

            phone = False
            if user:
                # try to get phone from related employee first
                emp = HrEmployee.search([("user_id", "=", user.id)], limit=1)
                phone = (
                    emp.mobile_phone
                    or emp.work_phone
                    or user.partner_id.mobile
                    or user.partner_id.phone
                )
            rec.current_approver_phone = phone or False

    @api.depends(
        "l1_disc_attendance", "l1_disc_lateness", "l1_disc_rules",
        "l1_res_task_completion", "l1_res_work_quality",
        "l1_res_job_knowledge", "l1_res_creativity",
        "l1_att_communication", "l1_att_social", "l1_att_teamwork",
        "l1_att_emotion", "l1_att_ethic",
    )
    def _compute_l1_scores(self):
        for rec in self:
            def _to_float(val):
                try:
                    return float(val) if val else 0.0
                except Exception:
                    return 0.0

            # Kedisiplinan
            disc_vals = [
                _to_float(rec.l1_disc_attendance),
                _to_float(rec.l1_disc_lateness),
                _to_float(rec.l1_disc_rules),
            ]
            filled_disc = [v for v in disc_vals if v]
            rec.l1_disc_total = sum(filled_disc) / len(filled_disc) if filled_disc else 0.0

            # Hasil Kerja
            res_vals = [
                _to_float(rec.l1_res_task_completion),
                _to_float(rec.l1_res_work_quality),
                _to_float(rec.l1_res_job_knowledge),
                _to_float(rec.l1_res_creativity),
            ]
            filled_res = [v for v in res_vals if v]
            rec.l1_res_total = sum(filled_res) / len(filled_res) if filled_res else 0.0

            # Sikap Kerja
            att_vals = [
                _to_float(rec.l1_att_communication),
                _to_float(rec.l1_att_social),
                _to_float(rec.l1_att_teamwork),
                _to_float(rec.l1_att_emotion),
                _to_float(rec.l1_att_ethic),
            ]
            filled_att = [v for v in att_vals if v]
            rec.l1_att_total = sum(filled_att) / len(filled_att) if filled_att else 0.0

            # Total skor evaluasi (30% / 30% / 40%)
            rec.l1_eval_total = (
                rec.l1_disc_total * 0.30 +
                rec.l1_res_total * 0.30 +
                rec.l1_att_total * 0.40
            )

            # Nilai akhir berdasarkan total (silakan adjust threshold kalau perlu)
            score = rec.l1_eval_total
            if score >= 3.50:
                rec.l1_eval_grade = "bs"
            elif score >= 3.00:
                rec.l1_eval_grade = "b"
            elif score >= 2.50:
                rec.l1_eval_grade = "c"
            elif score >= 2.00:
                rec.l1_eval_grade = "k"
            elif score > 0:
                rec.l1_eval_grade = "ks"
            else:
                rec.l1_eval_grade = False

    def action_open_cancel_wizard(self):
        """Open wizard popup"""
        return {
            "type": "ir.actions.act_window",
            "res_model": "hr.workflow.kontrak.cancel.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "active_id": self.id,
            },
        }

    @api.depends("employee_id", "employee_id.parent_id", "employee_id.parent_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            emp = rec.employee_id
            l1_emp = emp.parent_id
            l2_emp = l1_emp.parent_id if l1_emp else False
            l1_user = l1_emp.user_id if l1_emp else False
            l2_user = l2_emp.user_id if l2_emp else False

            # special rule: L2=Ooi (nik 1320664) only for employees in Senior Manager group
            if l2_emp and getattr(l2_emp, "x_nik_karyawan", "") == NIK_OOI:
                if not rec._employee_in_senior_manager_group(emp):
                    l2_user = l1_user

            rec.l1_user_id = l1_user.id if l1_user else False
            rec.l2_user_id = l2_user.id if l2_user else False

    def _employee_in_senior_manager_group(self, employee):
        user = employee.user_id
        if not user:
            return False
        try:
            sm = self.env.ref("hr_wf_kontrak.group_senior_manager")
        except ValueError:
            return False
        return sm in user.groups_id

    def _log_workflow_chatter(self, message):
        for rec in self:
            rec.message_post(
                body=rec._wf_message_with_timestamp(message),
                subtype_xmlid="mail.mt_note",
            )

    def _send_contract_renewal_email(self):
        for rec in self:
            employee = rec.employee_id
            email_to = employee.work_email or employee.x_personal_email
            if not email_to:
                continue

            employee_name = employee.name or "-"
            employee_nik = employee.x_nik_karyawan or "-"
            subject = _("Informasi Renewal Contract")
            body = f"""
            Dear Bapak/Ibu {employee_name} ({employee_nik}),<br/><br/>

            Dengan ini kami informasikan bahwa renewal contract Bapak/Ibu telah dikirimkan. Untuk pengecekan contract silakan dicek melalui GreatDay &gt; profile GD &gt; my profile &gt; employment data &gt; letter.<br/><br/>

            Mohon untuk ditandatangani kontrak tsb dan dikirimkan kembali ke email Industrial Relationship &lt;<a href="mailto:industrial.relationship@pmt.co.id">industrial.relationship@pmt.co.id</a>&gt; disertai dengan nama lengkap dan NIK karyawan Bapak/Ibu.<br/><br/>

            Demikian yang dapat kami sampaikan, terima kasih.<br/><br/>

            Regards,<br/>
            Industrial Relation
            """

            mail_values = {
                "subject": subject,
                "body_html": body,
                "email_to": email_to,
                "email_cc": "industrial.relationship@pmt.co.id",
                "email_from": "no-reply@pmt.co.id",
                "auto_delete": True,
            }

            try:
                self.env["mail.mail"].sudo().create(mail_values).send()
                _logger.info("📧 Renewal contract email sent to %s for %s", email_to, rec.name)
            except Exception as exc:
                _logger.warning("⚠️ Failed sending renewal contract email to %s: %s", email_to, exc)

    def _build_pkwt_queue_payload(self):
        self.ensure_one()
        return {
            "template_code": self.pkwt_template_id.template_code if self.pkwt_template_id else "",
            "template_name": self.pkwt_template_id.name if self.pkwt_template_id else "",
            "contract_number_gd": self.contract_number_gd or "",
            "employee_nik": self.employee_id.x_nik_karyawan or "",
            "employee_gd_id": self.employee_id.x_id_gd or "",
            "next_start": self.next_start.strftime("%Y-%m-%d %H:%M:%S") if self.next_start else "",
            "next_end": self.next_end.strftime("%Y-%m-%d %H:%M:%S") if self.next_end else "",
            "workflow_name": self.name or "",
        }

    def _log_pkwt_queue_step(self, status_state, response, status_code="200", payload=None, transaction_type="QUEUE_GENERATE_PKWT_LETTER"):
        for rec in self:
            rec.env["hr.greatday.log"].sudo().create({
                "transaction_type": transaction_type,
                "employee_id": rec.employee_id.id,
                "status_code": str(status_code),
                "status_state": status_state,
                "payload": json.dumps(payload or rec._build_pkwt_queue_payload()),
                "response": response,
                "workflow_model": rec._name,
                "workflow_res_id": rec.id,
            })

    def _validate_pkwt_generation_ready(self):
        self.ensure_one()
        if self.state != "done":
            raise UserError(_("PKWT queue requires the workflow to be in Done state."))
        if not self.pkwt_template_id:
            raise UserError(_("Please choose a PKWT Letter Template first."))
        if not getattr(self.employee_id, "x_id_gd", False):
            raise UserError(_("Employee GreatDay Employee ID (x_id_gd) is required."))
        if not self.employee_id.x_nik_karyawan:
            raise UserError(_("Employee NIK (x_nik_karyawan) is required."))
        if not self.next_start or not self.next_end:
            raise UserError(_("Please set next contract start & end date before generating PKWT letter."))

    def action_enqueue_pkwt_generation(self):
        Queue = self.env["hr.workflow.queue"].sudo()
        queued_any = False
        for rec in self:
            rec._validate_pkwt_generation_ready()
            existing_queue = Queue.search([
                ("model", "=", rec._name),
                ("res_id", "=", rec.id),
                ("endpoint", "=", "generate_pkwt_letter_gd"),
                ("status", "in", ["new", "processing"]),
            ], limit=1)
            if existing_queue:
                rec.write({
                    "pkwt_queue_status": "pending",
                    "pkwt_queue_requested_at": fields.Datetime.now(),
                    "pkwt_queue_last_error": False,
                })
                continue

            Queue.create({
                "model": rec._name,
                "res_id": rec.id,
                "endpoint": "generate_pkwt_letter_gd",
                "payload_json": json.dumps(rec._build_pkwt_queue_payload()),
                "status": "new",
            })
            queued_any = True
            rec.write({
                "pkwt_queue_status": "pending",
                "pkwt_queue_requested_at": fields.Datetime.now(),
                "pkwt_queue_last_error": False,
            })
            rec._log_pkwt_queue_step(
                status_state="pending",
                response="PKWT generation queued for cron processing.",
                status_code="202",
            )
        if queued_any:
            Queue._schedule_sender_cron(delay_minutes=1)
        return True

    def _ensure_employee_is_active(self):
        for rec in self:
            if not rec.employee_id:
                continue
            if not rec.employee_id.active:
                raise UserError(_("Archived employees cannot be used in Kontrak Workflow."))

    # @api.depends("employee_id", "employee_id.x_project_code")
    # def _compute_route_type(self):
    #     for rec in self:
    #         code = (rec.employee_id.x_project_code or "").upper()
    #         rec.route_type = "cogs" if "COGS" in code else "sgna"

    # ---- actions ----
    def action_submit(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            rec._ensure_employee_is_active()
            if rec.name == "/":
                rec.name = rec.env["ir.sequence"].next_by_code("hr.workflow.kontrak") or "/"
            if not rec.l1_user_id and not rec._is_super_admin():
                raise UserError(_("No L1 (atasan langsung) found for this employee."))
            rec.write({"state": "l1"})
            rec._log_workflow_chatter(
                _("Submitted by %s. Sent to L1 Review: %s.") %
                (self.env.user.name, rec.l1_user_id.name or "-")
            )
            rec._notify_group_super_admin(_("Kontrak – L1 Review"))
            rec._sla_activity(rec.l1_user_id, _("Kontrak – L1 Review"))
            rec._subscribe_super_admins()   # 👈 make super admin follow this doc

            rec._send_state_email(rec.l1_user_id, "L1 Review")

    def action_l1_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )

        # only L1 or super admin
        if not self._is_super_admin():
            self._ensure_user_is(self.mapped("l1_user_id"))

        # ==== NEW: ensure all L1 questions are answered ====
        for rec in self:
            required_radio = [
                ("l1_disc_attendance", "Jumlah Persentase Kehadiran"),
                ("l1_disc_lateness", "Jumlah Persentase Keterlambatan"),
                ("l1_disc_rules", "Ketaatan terhadap Aturan"),
                ("l1_res_task_completion", "Penyelesaian Tugas yang Diberikan"),
                ("l1_res_work_quality", "Kualitas Hasil Kerja"),
                ("l1_res_job_knowledge", "Pengetahuan Mengenai Pekerjaan"),
                ("l1_res_creativity", "Kreativitas dalam Bekerja"),
                ("l1_att_communication", "Keterampilan Berkomunikasi"),
                ("l1_att_social", "Keterampilan Sosial"),
                ("l1_att_teamwork", "Kerjasama"),
                ("l1_att_emotion", "Stabilitas Emosi"),
                ("l1_att_ethic", "Etika dan Sopan Santun"),
            ]
            required_notes = [
                ("l1_att_communication_note", "Penilaian Keterampilan Berkomunikasi"),
                ("l1_att_social_note", "Penilaian Keterampilan Sosial"),
                ("l1_att_teamwork_note", "Penilaian Kerjasama"),
                ("l1_att_emotion_note", "Penilaian Stabilitas Emosi"),
                ("l1_att_ethic_note", "Penilaian Etika dan Sopan Santun"),
            ]

            for fname, label in required_radio:
                if not getattr(rec, fname):
                    raise UserError(_(
                        "Mohon isi semua penilaian L1 terlebih dahulu.\n"
                        "Field belum terisi: %s"
                    ) % label)

            for fname, label in required_notes:
                if not (getattr(rec, fname) or "").strip():
                    raise UserError(_(
                        "Mohon isi keterangan untuk aspek Sikap Kerja.\n"
                        "Field belum terisi: %s"
                    ) % label)
        # ==== END validation ====

        self.write({"state": "l2"})
        for rec in self:
            if rec.l2_user_id:
                rec._log_workflow_chatter(
                    _("L1 approved by %s. Sent to L2 Review: %s.") %
                    (self.env.user.name, rec.l2_user_id.name or "-")
                )
                rec._notify_group_super_admin(_("Kontrak – L2 Review"))
                rec._sla_activity(rec.l2_user_id, _("Kontrak – L2 Review"))

                rec._send_state_email(rec.l2_user_id, "L2 Review")
            else:
                rec.write({"state": "hod"})
                rec._log_workflow_chatter(
                    _("L1 approved by %s. L2 approver not found, sent to HOD Review.") %
                    self.env.user.name
                )

                if rec.hod_group_id and rec.hod_group_id.users:
                    for user in rec.hod_group_id.users:
                        rec._send_state_email(user, "HOD Review")

    def action_l2_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        if not self._is_super_admin():
            self._ensure_user_is(self.mapped("l2_user_id"))
        for rec in self:
            if rec.route_type == "sgna":
                rec.write({"state": "hod"})
                rec._log_workflow_chatter(
                    _("L2 approved by %s. Route SG&A, sent to HOD Review.") %
                    self.env.user.name
                )
                rec._notify_group_super_admin(_("Kontrak – HOD Review"))
                rec._notify_group(rec.hod_group_id, _("Kontrak – HOD Review"))

                if rec.hod_group_id and rec.hod_group_id.users:
                    for user in rec.hod_group_id.users:
                        rec._send_state_email(user, "HOD Review")
            else:
                rec.write({"state": "ir"})
                rec._log_workflow_chatter(
                    _("L2 approved by %s. Route COGS, sent to IR Review.") %
                    self.env.user.name
                )
                rec._notify_group_super_admin(_("Kontrak – IR Review"))
                rec._notify_group(rec.ir_group_id, _("Kontrak – IR Final"))

                if rec.ir_group_id and rec.ir_group_id.users:
                    for user in rec.ir_group_id.users:
                        rec._send_state_email(user, "IR Review")

    def action_hod_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        if not self._is_super_admin():
            self._ensure_user_in_group(self.env.ref("hr_wf_kontrak.group_hod"))
        self.write({"state": "ir"})
        for rec in self:
            rec._log_workflow_chatter(
                _("HOD approved by %s. Sent to IR Final.") %
                self.env.user.name
            )
            rec._notify_group_super_admin(_("Kontrak – IR Final"))
            rec._notify_group(rec.ir_group_id, _("Kontrak – IR Final"))

            if rec.ir_group_id and rec.ir_group_id.users:
                for user in rec.ir_group_id.users:
                    rec._send_state_email(user, "IR Final")

    # def action_ir_finalize(self):
    #     self._ensure_user_in_group(self.env.ref("hr_wf_kontrak.group_ir"))
    #     for rec in self:
    #         if not rec.next_start or not rec.next_end:
    #             raise UserError(_("Please set next contract period before finalize."))
    #     self.write({"state": "done", "api_status": "pending"})
    #     self._enqueue_api()

    def action_ir_finalize(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        """Finalize contract and sync to GreatDayHR"""
        if not self._is_super_admin():
            self._ensure_user_in_group(self.env.ref("hr_wf_kontrak.group_ir"))
        # Connector = self.env["hr.greatday.connector"]

        # for rec in self:
        #     if not rec.next_start or not rec.next_end:
        #         raise UserError(_("Please set next contract start & end date before finalize."))

        #     if not rec.employee_id.x_nik_karyawan:
        #         raise UserError(_("Employee NIK must be filled before syncing to GreatDayHR."))

        #     # ✅ Prepare API payload
        #     payload = {
        #         "transactionEffectiveDate": rec.next_start.strftime("%Y-%m-%d %H:%M:%S"),
        #         "endDate": rec.next_end.strftime("%Y-%m-%d %H:%M:%S"),
        #         "employmentStartDate": rec.next_start.strftime("%Y-%m-%d %H:%M:%S"),
        #         # Optional fields if required later:
        #         # "jobStatus": rec.employee_id.x_employee_status or None,
        #     }

        #     # ✅ Send update to GreatDay
        #     response = Connector.send_transaction(
        #         employee=rec.employee_id,
        #         transaction_type="EMPSTATUSCHANGE",
        #         extra_data=payload,
        #     )


        #     rec.message_post(
        #         body=_("✅ Sent contract renewal update to GreatDayHR<br/>"
        #             "New Period: %s → %s") % (
        #                 rec.next_start, rec.next_end
        #             )
        #     )

        for rec in self:
            if rec.employee_user_id:
                rec._send_state_email(rec.employee_user_id, "Kontrak Finalized")

        # ✅ Update Workflow State once all API calls succeed
        self.write({
            "state": "done",
            "api_status": "ok",
        })
        self._log_workflow_chatter(
            _("IR finalized by %s. Contract workflow completed.") %
            self.env.user.name
        )

        return True

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        self.write({"state": "cancel"})
        self._log_workflow_chatter(
            _("Cancelled by %s.") % self.env.user.name
        )

    # ---- SLA helpers ----
    def _sla_activity(self, user, summary):
        days = 7
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary,
            note=_("SLA: %s days.") % days,
            # date_deadline=fields.Date.to_string(date.today() + timedelta(days=days)),
            date_deadline = fields.Date.to_string(date.today()),
        )

    def _notify_group(self, group, summary):
        if group:
            for user in group.users:
                self._sla_activity(user, summary)

    # ---- guards ----
    def _ensure_user_is(self, allowed_users):
        """Allow only specific users OR workflow super admin."""
        if self._is_super_admin():
            return
        if self.env.user not in allowed_users:
            raise UserError(_("You are not allowed to perform this action."))

    def _ensure_user_in_group(self, group):
        """Allow only specific group OR workflow super admin."""
        if self._is_super_admin():
            return
        if group not in self.env.user.groups_id:
            raise UserError(_("Only members of %s can perform this action.") % group.name)

    # ---- API queue (stub) ----
    def _enqueue_api(self):
        for rec in self:
            payload = {
                "employee_id": rec.employee_id.id,
                "employee_name": rec.employee_id.name,
                "next_start": str(rec.next_start or ""),
                "next_end": str(rec.next_end or ""),
                "route": rec.route_type,
                "number": rec.name,
            }
            self.env["hr.workflow.queue"].create({
                "model": rec._name,
                "res_id": rec.id,
                "endpoint": "/api/contract/create",
                "payload_json": json.dumps(payload),
            })

    def action_generate_pkwt_letter_gd(self):
        """Generate & publish PKWT letter in GreatDayHR based on selected template."""

        self.ensure_one()
        started_at = time.perf_counter()

        def _log_pkwt(status_state, response, status_code):
            payload = {
                "template_code": self.pkwt_template_id.template_code if self.pkwt_template_id else "",
                "contract_number_gd": self.contract_number_gd or "",
                "employee_nik": self.employee_id.x_nik_karyawan or "",
                "employee_gd_id": self.employee_id.x_id_gd or "",
                "next_start": self.next_start.strftime("%Y-%m-%d %H:%M:%S") if self.next_start else "",
                "next_end": self.next_end.strftime("%Y-%m-%d %H:%M:%S") if self.next_end else "",
            }
            self.env["hr.greatday.log"].sudo().create({
                "transaction_type": "GENERATE_PKWT_LETTER",
                "employee_id": self.employee_id.id,
                "status_code": str(status_code),
                "status_state": status_state,
                "payload": json.dumps(payload),
                "response": response,
                "workflow_model": self._name,
                "workflow_res_id": self.id,
                "duration_seconds": round(time.perf_counter() - started_at, 2),
            })

        # Only allow in Done state (as per your current logic)
        if self.state != "done":
            raise UserError(_("This action can only be used in Done state."))

        # Must choose template
        if not self.pkwt_template_id:
            raise UserError(_("Please choose a PKWT Letter Template first."))

        # Employee must have GreatDay Employee ID
        if not getattr(self.employee_id, "x_id_gd", False):
            raise UserError(_("Employee GreatDay Employee ID (x_id_gd) is required."))

        template_code = self.pkwt_template_id.template_code
        if not template_code:
            raise UserError(_("Selected template has no template code configured."))

        # ------------------------------------------------------------------
        # 0. Send EMPSTATUSCHANGE via connector (your existing part)
        # ------------------------------------------------------------------
        Connector = self.env["hr.greatday.connector"]

        if not self.next_start or not self.next_end:
            raise UserError(_("Please set next contract start & end date before generating PKWT letter."))


        # -----------------------------------------------
        # 0. VALIDATION
        # -----------------------------------------------
        if not self.employee_id.x_nik_karyawan:
            raise UserError("Employee NIK (x_nik_karyawan) is required.")

        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token") or Connector._refresh_token()
        session = requests.Session()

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
                "customField10": self.contract_number_gd,
                "transactionType": "PERSONALUPDATE",
                "empNo": self.employee_id.x_nik_karyawan,
                "employmentStartDate": self.next_start.strftime("%Y-%m-%d %H:%M:%S"),
                "employmentEndDate": self.next_end.strftime("%Y-%m-%d %H:%M:%S"),
            }

        ]

        update_res = session.post(update_url, json=update_payload, headers=update_headers, timeout=30)

        if update_res.status_code == 401:
            token = Connector._refresh_token()
            update_headers["Authorization"] = "Bearer " + token
            update_res = session.post(update_url, json=update_payload, headers=update_headers, timeout=30)

        if update_res.status_code not in (200, 201):
            # If you want this to be non-blocking, change this to message_post instead of raise
            raise UserError(f"GreatDay EMP UPDATE failed: {update_res.text}")

        #########################################################################################################################################################
        #########################################################################################################################################################
        #########################################################################################################################################################

        payload_status = {
            "transactionEffectiveDate": self.next_start.strftime("%Y-%m-%d %H:%M:%S"),
            # "endDate": self.next_end.strftime("%Y-%m-%d %H:%M:%S"),
            "employmentStartDate": self.next_start.strftime("%Y-%m-%d %H:%M:%S"),
            "employmentEndDate": self.next_end.strftime("%Y-%m-%d %H:%M:%S"),
            # "jobStatus": self.employee_id.x_employee_status or None,
        }

        Connector.send_transaction(
            employee=self.employee_id,
            transaction_type="EMPSTATUSCHANGE",
            extra_data=payload_status,
        )

        # =========================================================
        # 1. LOGIN TO GREATDAY (ENTERPRISE)
        # =========================================================
        login_url = "https://enterprise3.greatdayhr.com/auth/login"

        payload_login = {
            "username": "1312166",
            "password": "8C965774075C12277885BED094E7A62070F3B03D",
            "pswd": "8C965774075C12277885BED094E7A62070F3B03D",
            "npwd": "50063B1E0F5E5A22FEE53880B664A14D3B6E3F92",
            "ist": "sfgo11479",
            "preLoginData": {
                "SFPATH": "http://172.17.200.215:8082/sf6/index.cfm",
                "SF7PATH": "https://workplaze.dataon.com",
                "MODE": [],
                "ACCOUNT": "sfgo11479",
                "IST": "11479",
                "CUSTOM": [],
                "ACCOUNTNAME": "PMT Group",
                "GOPATH": "https://apigreatday.dataon.com",
                "GOPATHNEW": "https://enterprise3.greatdayhr.com",
                "PAYROLLPATH": "https://payroll.greatdayhr.com",
            },
            "deviceInfo": {
                "SFGOVersionNumber": "",
                "SFGOVersionCode": "",
                "Model": "Chrome",
                "Platform": "Browser",
                "Version": "142.0.0.0",
                "DeviceID": None,
                "IMEI": None,
                "Ready": True,
                "tokenFCM": "",
            },
            "keep": True,
            "versionApps": {
                "code": "",
                "number": "",
            },
            "language": "en",
            "ssoAuthCode": False,
            "ssoTAM": False,
        }

        def _gd_get_encode(e: str) -> str:
            """Replicate GreatDay getEncode()"""
            result = ""
            for ch in e:
                code = ord(ch)

                if 0x80 <= code <= 0x7FF:
                    result += chr(192 | (code >> 6))
                    result += chr(128 | (code & 63))

                elif 0x800 <= code <= 0xFFFF:
                    result += chr(224 | (code >> 12))
                    result += chr(128 | ((code >> 6) & 63))
                    result += chr(128 | (code & 63))

                else:
                    result += ch

            return result


        def _gd_rotl(value, shift):
            return ((value << shift) | (value >> (32 - shift))) & 0xFFFFFFFF


        def _gd_f(t, b, c, d):
            if t == 0:
                return (b & c) ^ (~b & d)
            elif t == 1 or t == 3:
                return b ^ c ^ d
            elif t == 2:
                return (b & c) ^ (b & d) ^ (c & d)


        def _gd_to_hex(value):
            result = ""
            for i in range(7, -1, -1):
                result += format((value >> (4 * i)) & 0xF, "x")
            return result


        def _gd_set_hash(e: str):
            """Custom SHA1 implementation used by GreatDay"""
            e = _gd_get_encode(e)
            K = [1518500249, 1859775393, 2400959708, 3395469782]

            e += "\x80"
            blocks = math.ceil((len(e) / 4 + 2) / 16)
            M = []

            for i in range(blocks):
                block = []
                for j in range(16):
                    idx = 64 * i + 4 * j

                    def char_code(k):
                        return ord(e[k]) if k < len(e) else 0

                    value = (
                        (char_code(idx) << 24) |
                        (char_code(idx + 1) << 16) |
                        (char_code(idx + 2) << 8) |
                        (char_code(idx + 3))
                    )
                    block.append(value)

                M.append(block)

            M[-1][14] = math.floor((8 * (len(e) - 1)) / (2 ** 32))
            M[-1][15] = (8 * (len(e) - 1)) & 0xFFFFFFFF

            h0 = 1732584193
            h1 = 4023233417
            h2 = 2562383102
            h3 = 271733878
            h4 = 3285377520

            for block in M:
                W = [0] * 80

                for i in range(16):
                    W[i] = block[i]

                for i in range(16, 80):
                    W[i] = _gd_rotl(W[i - 3] ^ W[i - 8] ^ W[i - 14] ^ W[i - 16], 1)

                a, b, c, d, e_val = h0, h1, h2, h3, h4

                for i in range(80):
                    t = i // 20
                    temp = (
                        _gd_rotl(a, 5)
                        + _gd_f(t, b, c, d)
                        + e_val
                        + K[t]
                        + W[i]
                    ) & 0xFFFFFFFF

                    e_val = d
                    d = c
                    c = _gd_rotl(b, 30)
                    b = a
                    a = temp

                h0 = (h0 + a) & 0xFFFFFFFF
                h1 = (h1 + b) & 0xFFFFFFFF
                h2 = (h2 + c) & 0xFFFFFFFF
                h3 = (h3 + d) & 0xFFFFFFFF
                h4 = (h4 + e_val) & 0xFFFFFFFF

            result = (
                _gd_to_hex(h0)
                + _gd_to_hex(h1)
                + _gd_to_hex(h2)
                + _gd_to_hex(h3)
                + _gd_to_hex(h4)
            )

            return result.upper()


        def _gd_sort_recursive(obj):
            if isinstance(obj, list):
                return [_gd_sort_recursive(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _gd_sort_recursive(obj[k]) for k in sorted(obj.keys())}
            return obj


        def generate_x_gd_params(payload: dict, secret="5unf15hD4740N", rounds=7) -> str:
            """
            Generate GreatDay X-GD-Params header value
            """

            # Normalize like frontend
            payload = unicodedata.normalize("NFKC", json.dumps(payload))
            payload = json.loads(payload)

            # Sort keys recursively
            sorted_body = _gd_sort_recursive(payload)

            # Compact JSON (NO SPACES)
            body_string = json.dumps(sorted_body, separators=(",", ":")).strip()

            # Reverse secret (same as getHash logic)
            reversed_secret = secret[::-1]

            result = _gd_set_hash(body_string + reversed_secret)

            for _ in range(1, rounds):
                result = _gd_set_hash(result + reversed_secret)

            return result

        login_headers = {
            "Content-Type": "application/json",
            "X-Gd-Params": generate_x_gd_params(payload_login),
        }

        try:
            login_res = session.post(login_url, json=payload_login, headers=login_headers, timeout=30)
        except Exception as e:
            raise UserError(_("Error connecting to GreatDay login: %s") % e)

        if login_res.status_code not in (200, 201):
            raise UserError(_("Login to GreatDay failed: %s") % login_res.text)

        login_json = login_res.json()
        auth_token = login_json.get("id")
        if not auth_token:
            raise UserError(_("GreatDay login failed: Missing Authorization ID."))

        # # =========================================================
        # # 2. ADD CAREER (STATUSCHANGE) BEFORE GENERATE LETTER
        # # =========================================================
        # career_url = "https://enterprise3.greatdayhr.com/sfCareer/addCareer?=null"

        # # Safeties on dates
        # eff_date = (self.next_start or fields.Date.today()).strftime("%Y-%m-%d %H:%M:%S")
        # employment_end = (self.next_end or fields.Date.today()).strftime("%Y-%m-%d %H:%M:%S")

        # # ambil empNo dari NIK kalau ada, fallback kosong
        # emp_no = getattr(self.employee_id, "x_nik_karyawan", "") or (self.employee_id.identification_id or "")

        # # supervisor GD ID (kalau ada), fallback "0"
        # spv_parent = getattr(self.employee_id.parent_id, "x_id_gd", "") or "0"

        # career_payload = {
        #     "empId": self.employee_id.x_id_gd,           # e.g. DO253287
        #     "effdate": eff_date,                         # "2025-11-23"
        #     "careerType": "MOVEMENT",
        #     "careerDetailCode": "STATUSCHANGE",
        #     "notifyEmp": True,
        #     "notyfyCurrentSPV": True,
        #     "notifyNewSpv": False,
        #     "employmentEnddate": employment_end,         # "2026-01-01"
        #     "data": {
        #         "isAutomatedNik": None,
        #         "isUserNameSameEmpNo": True,
        #         "employeeNo": emp_no or "DUMMY1001",     # fallback dummy
        #         "userName": "",
        #         "workLocationCode": getattr(self.employee_id, "x_work_location_code", "WL37"),
        #         "posCode": getattr(self.employee_id, "x_pos_code", "GROUP_10_POS1"),
        #         "costcenterCode": getattr(self.employee_id, "x_costcenter_code", "COGS"),
        #         "gradeCode": getattr(self.employee_id, "x_grade_code", "JL_08"),
        #         "jobstatusCode": getattr(self.employee_id, "x_jobstatus_code", "GROUP"),
        #         "empStatus": getattr(self.employee_id, "x_emp_status", "CONTRACT"),
        #         "companyId": getattr(self.employee_id, "x_company_id_gd", 35291),
        #         "shiftgroupcode": None,
        #         "startshiftorder": None,
        #         "deleteFuncAuth": None,
        #         "usergroupIds": None,
        #         "spvParent": spv_parent,                # e.g. DO250015
        #         "mgrParent": "0",
        #         "remark": "",
        #         "attachment": "",
        #     },
        #     # kalau kamu punya nomor sejarah khusus di Odoo, bisa mapping ke sini
        #     "historyNo": getattr(self, "history_no", "") or "CTL%s%s" % (
        #         self.employee_id.x_nik_karyawan or "",
        #         fields.Date.today().strftime("%Y%m%d"),
        #     ),
        # }

        # try:
        #     career_res = requests.post(
        #         career_url,
        #         json=career_payload,
        #         headers={"Authorization": auth_token, "Content-Type": "application/json"},
        #         timeout=30,
        #     )
        # except Exception as e:
        #     raise UserError(_("Error calling GreatDay Career API: %s") % e)

        # if career_res.status_code not in (200, 201):
        #     raise UserError(_("Failed to add Career (STATUSCHANGE) in GreatDay: %s") % career_res.text)

        # =========================================================
        # 3. GENERATE LETTER (PARSE TEMPLATE)
        # =========================================================
        
        gen_url = "https://enterprise3.greatdayhr.com/letter-template/parseTemplate?"
        
        notes_value = (self.ir_note or self.l2_note or self.l1_note or "").strip()
        due_date = self.next_end or (fields.Date.context_today(self) + timedelta(days=7))
        payload_generate = {
            "templateCode": template_code,
            "empIds": [self.employee_id.x_id_gd],
            "notes": notes_value,
            "signeeIds": [],
            "numberingPatternId": None,
            "dueDate": due_date.strftime("%Y-%m-%d"),
        }
        
        sha1_hash_letter = generate_x_gd_params(payload_generate)
        headers = {
            "Authorization": auth_token,
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Gd-Params": sha1_hash_letter,
        }
        # ---------------------------
        # FIRST ATTEMPT
        # ---------------------------

        gen_res = session.post(gen_url, json=payload_generate, headers=headers, timeout=30)

        # ---------------------------
        # CHECK ERROR
        # ---------------------------
        need_retry = False

        # raise UserError(gen_res.status_code)

        if gen_res.status_code not in (200, 201):
            try:
                msg = gen_res.json().get("message", "")
            except:
                msg = gen_res.text or ""

            # GD standard error "sorry something went wrong"
            if gen_res.status_code == 422 or "something went wrong" in msg.lower() or "general-" in msg:
                need_retry = True

        # ---------------------------
        # RETRY LOGIC (switch company)
        # ---------------------------
        if need_retry:
            # # Refresh enterprise auth token first, then switch company.
            # login_res = session.post(login_url, json=payload_login, headers=login_headers, timeout=30)
            # if login_res.status_code in (200, 201):
            #     new_auth = (login_res.json() or {}).get("id")
            #     if new_auth:
            #         auth_token = new_auth
            #         headers["Authorization"] = auth_token

            self._gd_switch_company(auth_token, session=session)

            # Retry parseTemplate
            gen_res = session.post(gen_url, json=payload_generate, headers=headers, timeout=30)


        # ---------------------------
        # FINAL VALIDATION
        # ---------------------------
        if gen_res.status_code not in (200, 201):
            detail = gen_res.text or ""
            try:
                parsed = gen_res.json()
                detail = parsed.get("message") or parsed.get("error") or detail
            except Exception:
                pass

            if gen_res.status_code == 422:
                raise UserError(
                    _(
                        "Failed to generate letter (422 Unprocessable Entity).\n"
                        "Please verify templateCode, empIds, numberingPatternId, dueDate, and active company context.\n"
                        "GreatDay response: %s"
                    ) % detail
                )

            raise UserError(_("Failed to generate letter (%s): %s") % (gen_res.status_code, detail))

        # =========================================================
        # 4. GET GENERATED LETTER ID (seqId) FROM HISTORY
        # =========================================================
        history_url = "https://enterprise3.greatdayhr.com/letter-template/getTemplateHistory?page=1&limit=20"

        payload_history = {
            "endDate": "",
            "generatedBy": "",
            "search": "",
            "startDate": "",
            "status": ""
        }

        sha1_hash_get_letter = generate_x_gd_params(payload_history)

        hist_res = session.post(
            history_url,
            json=payload_history,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_get_letter},
            timeout=30,
        )


        if hist_res.status_code not in (200, 201):
            raise UserError(_("Failed to fetch generated PKWT letter history: %s") % hist_res.text)

        hist_json = hist_res.json() or {}
        data_list = hist_json.get("data", []) or []

        if not data_list:
            raise UserError(_("No generated PKWT letter found in GreatDay history."))

        filtered = [
            d for d in data_list
            if d.get("templateId") == template_code
            and d.get("empId") == (self.employee_id.x_id_gd or "")
        ]
        if not filtered:
            filtered = [data_list[0]]

        latest_letter = filtered[0]
        header_id = latest_letter.get("seqId")

        if not header_id:
            raise UserError(_("GreatDay response missing seqId (headerId) for PKWT letter."))

        # =========================================================
        # 5. PUBLISH LETTER
        # =========================================================
        publish_url = "https://enterprise3.greatdayhr.com/letter-template/publishAll?=null"

        payload_publish = {
            "templateCode": template_code,
            "headerId": header_id,
            "reason": "",
        }


        sha1_hash_publish = generate_x_gd_params(payload_publish)


        publish_res = session.put(
            publish_url,
            json=payload_publish,
            headers={"Authorization": auth_token, "Content-Type": "application/json", "X-Gd-Params":sha1_hash_publish},
            timeout=30,
        )


        if publish_res.status_code not in (200, 201):
            raise UserError(_("Failed to publish PKWT letter: %s") % publish_res.text)

        # =========================================================
        # SUCCESS
        # =========================================================
        self.message_post(body=self._wf_message_with_timestamp(_(
            "✅ GreatDay PKWT Letter generated and published successfully.<br/>"
            "Template: %s<br/>Employee: %s"
        ) % (self.pkwt_template_id.name, self.employee_id.name)))
        self.write({
            "pkwt_queue_status": "success",
            "pkwt_queue_processed_at": fields.Datetime.now(),
            "pkwt_queue_last_error": False,
        })
        self._send_contract_renewal_email()
        _log_pkwt("success", "GreatDay PKWT Letter generated and published successfully.", 200)

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("GreatDay PKWT Letter generated and published successfully."),
                "sticky": False,
                "type": "success",
            },
        }
    
    # ============================================================
    # Button 1: Check employees whose contract ends 0 to 37 days from now
    # ============================================================
    def action_check_upcoming_contracts(self):
        today = date.today()
        future_limit = today + timedelta(days=37)

        employees = self.env["hr.employee"].search([
            ("x_contract_end_date", ">=", fields.Date.to_string(today)),
            ("x_contract_end_date", "<=", fields.Date.to_string(future_limit)),
            ("active", "=", True),
        ])

        if not employees:
            raise UserError("No employees with contract ending between today and the next 37 days.")

        return self._create_kontrak_from_employees(employees, "UPCOMING")

    # ============================================================
    # Button 2: Check employees whose contract ended in the last 37 days
    # ============================================================
    def action_check_past_contracts(self):
        today = date.today()
        past_limit = today - timedelta(days=37)

        employees = self.env["hr.employee"].search([
            ("x_contract_end_date", ">=", fields.Date.to_string(past_limit)),
            ("x_contract_end_date", "<=", fields.Date.to_string(today)),
            ("active", "=", True),
        ])

        if not employees:
            raise UserError("No employees with contract ending in the past 37 days.")

        return self._create_kontrak_from_employees(employees, "PAST")

    # ============================================================
    # Helper function to create workflows
    # ============================================================
    def _create_kontrak_from_employees(self, employees, label):
        wf_model = self.env["hr.workflow.kontrak"]
        seq = self.env["ir.sequence"]
        created = 0
        skipped = 0

        employees = employees.filtered(lambda emp: emp.active)

        for emp in employees:

            # Skip if workflow already exists
            existing = wf_model.search([
                ("employee_id", "=", emp.id),
                ("state", "in", ["draft", "l1", "l2", "hod", "ir"])
            ], limit=1)

            if existing:
                skipped += 1
                continue

            # Create new workflow
            wf = wf_model.create({
                "employee_id": emp.id,
                "next_start": emp.x_contract_end_date + timedelta(days=1)
                    if emp.x_contract_end_date else None,
                "next_end": emp.x_contract_end_date + timedelta(days=365)
                    if emp.x_contract_end_date else None,
            })

            wf.name = seq.next_by_code("hr.workflow.kontrak") or "/"
            wf.action_submit()
            created += 1

        msg = (
            f"Process: {label}\n"
            f"Created: {created}\n"
            f"Skipped (already exist): {skipped}\n"
            f"Total checked: {len(employees)}"
        )

        _logger.info(msg)

        # Show popup summary to user
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Kontrak WF Check Completed",
                "message": msg.replace("\n", "<br/>"),
                "type": "success",
                "sticky": False,
            },
        }
    
    def _gd_switch_company(self, auth_token, company_id=None, session=None):
        session = session or requests.Session()
        self.ensure_one()

        # Company mapping by template name:
        # - contains "HUP" -> 35292
        # - otherwise      -> 35290
        if not company_id:
            template_name = (self.pkwt_template_id.name or "").upper()
            company_id = 35292 if "HUP" in template_name else 35290


        switch_url = f"https://enterprise3.greatdayhr.com/auth/switchCompany?companyId={company_id}"

        return session.get(
            switch_url,
            headers={"Authorization": auth_token},
            timeout=30,
        )

    def action_blast_approver_email(self):
        """Send email to each approver with list of employees waiting for their approval,
        and send a confirmation email to IR.
        """

        # 1) Collect all records in states that require approval
        workflows = self.search([
            ("state", "in", ["l1", "l2", "hod", "ir"])
        ])

        if not workflows:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "No Pending Approvals",
                    "message": "Tidak ada kontrak yang menunggu approval.",
                    "type": "warning",
                    "sticky": False,
                },
            }

        # 2) Group workflows by approver
        approver_map = {}

        for wf in workflows:
            approver = wf.current_approver_id
            if not approver or not approver.email:
                continue
            approver_map.setdefault(approver, []).append(wf)

        # 3) If no approvers found
        if not approver_map:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "No Approvers Found",
                    "message": "Tidak ada approver yang memiliki email.",
                    "type": "danger",
                    "sticky": False,
                },
            }

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')

        sent_to = []   # 👈 track who actually received emails

        # 4) Send email per approver
        for approver, wf_list in approver_map.items():
            _logger.info("📧 Sending kontrak blast to %s", approver.email)

            pending_html = "<br/>".join(
                f"- {wf.employee_id.name} (Status: {wf.state.upper()})"
                for wf in wf_list
            )

            kontrak_url = f"{base_url}/web#model=hr.workflow.kontrak&view_type=list"

            mail_subject = f"Kontrak Workflow - Pending Approval untuk {approver.name}"

            mail_body = f"""
            Halo <strong>{approver.name}</strong>,<br/><br/>
            Berikut adalah daftar karyawan yang menunggu approval Anda:<br/><br/>
            {pending_html}<br/><br/>
            Anda dapat melihat detail kontrak <a href="{kontrak_url}" target="_blank">di sini</a>.<br/><br/>
            Berikut guidance penggunaan Odoo:<br/><br/>
            https://drive.google.com/file/d/1Cmgq2NJEsk9vH6LMDxOLMmHaK2NakgQV/view?usp=sharing<br/><br/>
            Terima kasih,<br/>
            Sistem Odoo Kontrak Workflow
            """

            mail_values = {
                "subject": mail_subject,
                "body_html": mail_body,
                "email_to": approver.email,
                "email_from": "no-reply@pmt.co.id",
                "auto_delete": True,
            }

            self.env["mail.mail"].sudo().create(mail_values).send()
            sent_to.append(approver.email)

        # =========================================================
        # 5) SEND CONFIRMATION EMAIL TO IR
        # =========================================================

        ir_email = "industrial.relationship@pmt.co.id"

        ir_subject = "Kontrak Workflow - Approval Blast Sent"

        ir_body = f"""
        Halo IR Team,<br/><br/>
        Email blast untuk approver kontrak telah berhasil dikirim.<br/><br/>
        <strong>Jumlah approver:</strong> {len(sent_to)}<br/>
        <strong>Dikirim ke:</strong><br/>
        {"<br/>".join(sent_to) if sent_to else "-"}<br/><br/>
        Waktu pengiriman: {fields.Datetime.now()}<br/><br/>
        Salam,<br/>
        Sistem Odoo Kontrak Workflow
        """

        ir_mail_values = {
            "subject": ir_subject,
            "body_html": ir_body,
            "email_to": ir_email,
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }

        self.env["mail.mail"].sudo().create(ir_mail_values).send()

        # =========================================================
        # 6) Popup notification after sending all emails
        # =========================================================

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Blast Email Sent",
                "message": "Semua approver telah menerima daftar kontrak yang menunggu approval. IR juga telah diinformasikan.",
                "type": "success",
                "sticky": False,
            },
        }
    
    def _send_state_email(self, user, summary):
        """Send email notification to next approver."""
        if not user or not user.email:
            return

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        record_url = f"{base_url}/web#id={self.id}&model=hr.workflow.kontrak&view_type=form"

        subject = f"Kontrak Workflow - {summary}"

        body = f"""
        Halo <strong>{user.name}</strong>,<br/><br/>
        Anda memiliki kontrak yang menunggu approval Anda.<br/><br/>
        <strong>Nomor:</strong> {self.name}<br/>
        <strong>Karyawan:</strong> {self.employee_id.name}<br/>
        <strong>Status:</strong> {self.state.upper()}<br/><br/>
        Silakan buka kontrak <a href="{record_url}" target="_blank">di sini</a> untuk memproses approval.<br/><br/>
        Terima kasih,<br/>
        Sistem Odoo Kontrak Workflow
        """

        mail_values = {
            "subject": subject,
            "body_html": body,
            "email_to": user.email,
            "email_cc": "industrial.relationship@pmt.co.id",
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }

        try:
            self.env["mail.mail"].sudo().create(mail_values).send()
            _logger.info("📧 Approval email sent to %s for %s", user.email, self.name)
        except Exception as e:
            _logger.warning("⚠️ Failed sending email to %s: %s", user.email, e)
    
    
class HrWorkflowQueue(models.Model):
    _name = "hr.workflow.queue"
    _description = "WF Outbound Queue"

    model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    endpoint = fields.Char(required=True)
    payload_json = fields.Text()
    status = fields.Selection([("new","New"),("processing", "Processing"),("sent","Sent"),("error","Error")], default="new")
    attempts = fields.Integer(default=0)
    last_response = fields.Text()
    available_at = fields.Datetime(default=fields.Datetime.now, index=True)

    def _get_retry_delay_minutes(self, error_message):
        message = (error_message or "").lower()
        if "too many login attempts" in message:
            return 15
        if "login to greatday failed" in message or "error connecting to greatday login" in message:
            return 5
        return 1

    def _is_retryable_error(self, error_message):
        message = (error_message or "").lower()
        retryable_markers = [
            "too many login attempts",
            "login to greatday failed",
            "error connecting to greatday login",
            "timeout",
            "temporarily unavailable",
            "connection aborted",
            "connection reset",
            "remote end closed connection",
        ]
        return any(marker in message for marker in retryable_markers)

    @api.model
    def _schedule_sender_cron(self, delay_minutes=1):
        cron = self.env.ref("hr_wf_kontrak.ir_cron_hr_wf_queue_sender", raise_if_not_found=False)
        if cron:
            cron._trigger(at=fields.Datetime.now() + timedelta(minutes=delay_minutes))

    def _process_kontrak_pkwt_queue(self):
        self.ensure_one()
        record = self.env[self.model].sudo().browse(self.res_id)
        if not record.exists():
            raise UserError(_("Workflow record was not found."))

        payload = {}
        if self.payload_json:
            try:
                payload = json.loads(self.payload_json)
            except Exception:
                payload = {"raw_payload": self.payload_json}

        record.write({
            "pkwt_queue_status": "processing",
            "pkwt_queue_attempts": self.attempts,
            "pkwt_queue_last_error": False,
        })
        record._log_pkwt_queue_step(
            status_state="pending",
            response="Cron started PKWT generation attempt.",
            status_code="102",
            payload=payload or record._build_pkwt_queue_payload(),
        )
        record.action_generate_pkwt_letter_gd()
        record.write({
            "pkwt_queue_status": "success",
            "pkwt_queue_processed_at": fields.Datetime.now(),
            "pkwt_queue_last_error": False,
            "pkwt_queue_attempts": self.attempts,
        })
        record._log_pkwt_queue_step(
            status_state="success",
            response="Queued PKWT generation completed successfully.",
            status_code="200",
            payload=payload or record._build_pkwt_queue_payload(),
        )

    @api.model
    def cron_send(self):
        queue_domain = [
            ("status", "in", ["new", "error"]),
            ("attempts", "<", 10),
            "|",
            ("available_at", "=", False),
            ("available_at", "<=", fields.Datetime.now()),
        ]
        q = self.sudo().search(queue_domain, limit=1, order="available_at asc, id asc")
        if not q:
            return True

        next_delay_minutes = 1

        with self.env.cr.savepoint():
            q.write({
                "status": "processing",
                "attempts": q.attempts + 1,
            })
            try:
                if q.model == "hr.workflow.kontrak" and q.endpoint == "generate_pkwt_letter_gd":
                    q._process_kontrak_pkwt_queue()
                else:
                    raise UserError(_("Unsupported queue endpoint '%s' for model '%s'.") % (q.endpoint, q.model))
                q.write({
                    "status": "sent",
                    "last_response": "SUCCESS",
                    "available_at": False,
                })
            except Exception as exc:
                error_message = str(exc)
                retryable = q._is_retryable_error(error_message)
                retry_delay_minutes = q._get_retry_delay_minutes(error_message)
                next_delay_minutes = retry_delay_minutes if retryable else 1
                q.write({
                    "status": "error",
                    "last_response": error_message,
                    "available_at": fields.Datetime.now() + timedelta(minutes=retry_delay_minutes),
                })
                if q.model == "hr.workflow.kontrak":
                    record = self.env[q.model].sudo().browse(q.res_id)
                    if record.exists():
                        record.write({
                            "pkwt_queue_status": "pending" if retryable and q.attempts < 10 else "failed",
                            "pkwt_queue_processed_at": fields.Datetime.now(),
                            "pkwt_queue_last_error": error_message,
                            "pkwt_queue_attempts": q.attempts,
                        })
                        payload = {}
                        if q.payload_json:
                            try:
                                payload = json.loads(q.payload_json)
                            except Exception:
                                payload = {"raw_payload": q.payload_json}
                        record._log_pkwt_queue_step(
                            status_state="failed" if not retryable else "pending",
                            response=(
                                error_message
                                if not retryable
                                else _("Deferred retry in %(minutes)s minute(s): %(error)s") % {
                                    "minutes": retry_delay_minutes,
                                    "error": error_message,
                                }
                            ),
                            status_code="429" if retryable else "500",
                            payload=payload or record._build_pkwt_queue_payload(),
                        )

        remaining_queue = self.sudo().search_count([
            ("status", "in", ["new", "error"]),
            ("attempts", "<", 10),
        ])
        if remaining_queue:
            self._schedule_sender_cron(delay_minutes=next_delay_minutes)
        return True
            

class HrWorkflowKontrakCron(models.AbstractModel):
    _name = "hr.workflow.kontrak.cron"
    _description = "Kontrak Auto Trigger Cron"

    @api.model
    def cron_trigger_kontrak(self):
        Param = self.env["ir.config_parameter"].sudo()
        days = int(Param.get_param(PARAM_TRIGGER_DAYS, 30))
        target = date.today() + timedelta(days=days)
        emps = self.env["hr.employee"].search([
            ("x_contract_end_date", "=", fields.Date.to_string(target)),
            ("active", "=", True),
        ])
        seq = self.env["ir.sequence"]
        for emp in emps:
            exists = self.env["hr.workflow.kontrak"].search_count([
                ("employee_id","=",emp.id),
                ("state","in",["draft","l1","l2","hod","ir"])
            ])
            if exists:
                continue
            req = self.env["hr.workflow.kontrak"].create({"employee_id": emp.id})
            req.name = seq.next_by_code("hr.workflow.kontrak") or "/"
            req._subscribe_super_admins() 
            req.action_submit()
