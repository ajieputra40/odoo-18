# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import date, datetime, timedelta
from odoo.exceptions import UserError
import requests
import json
import hashlib
import logging
import unicodedata
import math
import base64
import os
import re
import tempfile
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

_logger = logging.getLogger(__name__)

class ExitClearanceAssetLine(models.Model):
    _name = "exit.clearance.asset.line"
    _description = "Exit Clearance Asset Line"

    clearance_id = fields.Many2one("hr.workflow.exit.clearance", string="Exit Clearance", ondelete="cascade")
    item_id = fields.Many2one("asset.item", string="Asset Item")
    name = fields.Char("Item Name", required=True)
    model_reference = fields.Reference(
        selection=[("fixed.asset.upload.line", "Fixed Asset"), ("vehicle.data", "Vehicle Data")],
        string="Linked Source",
    )
    department_type = fields.Selection([
        ("logistics", "Logistics"),
        ("it", "IT"),
        ("ga", "GA"),
    ], string="Department")
    cleared = fields.Boolean("Cleared")
    remarks = fields.Char("Remarks")

    @api.onchange("item_id")
    def _onchange_item_id(self):
        for rec in self:
            if rec.item_id:
                rec.name = rec.item_id.name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("item_id") and not vals.get("name"):
                vals["name"] = self.env["asset.item"].browse(vals["item_id"]).name
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("item_id") and "name" not in vals:
            vals = dict(vals)
            vals["name"] = self.env["asset.item"].browse(vals["item_id"]).name
        return super().write(vals)


class HRWorkflowExitClearance(models.Model):
    _name = "hr.workflow.exit.clearance"
    _description = "Exit Clearance Workflow"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    def _gd_letter_company_id(self, template_name):
        template_name = (template_name or "").upper()
        return 35292 if "HUP" in template_name else 35290

    name = fields.Char(
        string="Reference",
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("hr.workflow.exit.clearance"),
    )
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
    company_id = fields.Many2one(
        related="employee_id.company_id",
        string="Company",
        store=True,
        readonly=True,
    )
    currency_id = fields.Many2one(
        related="company_id.currency_id",
        string="Currency",
        store=True,
        readonly=True,
    )
    employee_cost_center = fields.Selection(
        related="employee_id.x_cost_center",
        string="Cost Center",
        store=True,
        readonly=True,
    )
    can_payroll_approve = fields.Boolean(
        compute="_compute_can_payroll_approve",
        string="Can Payroll Approve",
    )
    allowed_employee_ids = fields.Many2many(
        "hr.employee",
        compute="_compute_allowed_employees",
        string="Allowed Employees",
    )
    resignation_date = fields.Date(string="Resignation Date", tracking=True)
    clearance_date = fields.Date(string="Clearance Date", default=fields.Date.today, tracking=True)

    state = fields.Selection([
        ("draft", "Employee Submission"),
        ("logistics", "Logistics Approval"),
        ("it", "IT Approval"),
        ("scm", "SCM Approval"),
        ("asset", "Asset Approval"),
        ("admin_opex", "Admin Operation/Opex"),
        ("ga", "GA Approval"),
        ("payroll", "Payroll Approval"),
        ("ir", "IR Final"),
        ("done", "Completed"),
        ("cancel", "Cancelled"),
    ], string="Status", default="draft", tracking=True)

    logistics_approved = fields.Boolean(string="Logistics Cleared")
    scm_approved = fields.Boolean(string="SCM Cleared")
    asset_approved = fields.Boolean(string="Asset Cleared")
    it_approved = fields.Boolean(string="IT Cleared")
    admin_opex_approved = fields.Boolean(string="Admin Operation/Opex Cleared")
    ga_approved = fields.Boolean(string="GA Cleared")
    payroll_approved = fields.Boolean(string="Payroll Approved")
    ir_approved = fields.Boolean(string="IR Cleared")
    submitted_at = fields.Datetime(string="Submitted At", readonly=True, tracking=True)
    sla_deadline = fields.Datetime(string="SLA Deadline", compute="_compute_sla_info")
    sla_status = fields.Selection(
        [("on_time", "On Time"), ("overdue", "Over SLA"), ("done", "Done")],
        string="SLA Status",
        compute="_compute_sla_info",
    )
    current_approver_name = fields.Char(string="Current Approver", compute="_compute_approver_info", store=True)
    last_approver_id = fields.Many2one("res.users", string="Last Approver", readonly=True, tracking=True)
    logistics_attachment = fields.Binary(
        string="Logistics Attachment",
        attachment=False,
        help="Stored directly on the workflow record to avoid filestore permission issues on this server.",
    )
    logistics_attachment_filename = fields.Char(string="Logistics Attachment Filename")
    asset_deduction_amount = fields.Monetary(string="Asset Deduction Amount", currency_field="currency_id", tracking=True)
    asset_deduction_remarks = fields.Text(string="Asset Deduction Remarks", tracking=True)
    admin_opex_deduction_amount = fields.Monetary(string="Admin Operation/Opex Deduction", currency_field="currency_id", tracking=True)
    admin_opex_deduction_remarks = fields.Text(string="Admin Operation/Opex Remarks", tracking=True)
    ga_deduction_amount = fields.Monetary(string="GA Deduction Amount", currency_field="currency_id", tracking=True)
    ga_deduction_remarks = fields.Text(string="GA Deduction Remarks", tracking=True)
    payroll_base_deduction_amount = fields.Monetary(
        string="Payroll Base Deduction",
        currency_field="currency_id",
        compute="_compute_payroll_deduction_amounts",
        store=True,
    )
    payroll_final_deduction_amount = fields.Monetary(string="Payroll Final Deduction", currency_field="currency_id", tracking=True)
    payroll_deduction_remarks = fields.Text(string="Payroll Deduction Remarks", tracking=True)

    paklaring_sent = fields.Boolean(string="Paklaring Sent", readonly=True)
    paklaring_file = fields.Binary(string="Paklaring Letter")
    paklaring_filename = fields.Char(string="Paklaring Filename")
    paklaring_generated_at = fields.Datetime(string="Paklaring Generated At", readonly=True, tracking=True)

    paklaring_template_id = fields.Many2one(
        "hr.greatday.letter",
        string="PKWT Letter Template",
        tracking=True,
        domain="[('code_type', '=', 'termination')]",
        help="Hanya menampilkan template PKWT dari GreatDayHR.",
    )

    # ====================================================
    # NEW: Asset Tracking for Each Department
    # ====================================================
    logistics_line_ids = fields.One2many(
        "exit.clearance.asset.line", "clearance_id",
        string="Logistics Items",
        domain=[("department_type", "=", "logistics")],
    )
    it_line_ids = fields.One2many(
        "exit.clearance.asset.line", "clearance_id",
        string="IT Items",
        domain=[("department_type", "=", "it")],
    )
    ga_line_ids = fields.One2many(
        "exit.clearance.asset.line", "clearance_id",
        string="GA Items",
        domain=[("department_type", "=", "ga")],
    )
    # ====================================================
    # COMPUTE & ONCHANGE
    # ====================================================
    @api.depends("employee_id", "name")
    def _compute_allowed_employees(self):
        HrEmployee = self.env["hr.employee"]
        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)
        logistics_group = self.env.ref("hr_wf_mpd.group_logistics", raise_if_not_found=False)

        for rec in self:
            # IR / Logistics / privileged admin users -> boleh pilih semua employee
            if (
                (ir_group and ir_group in self.env.user.groups_id)
                or (logistics_group and logistics_group in self.env.user.groups_id)
                or rec._is_super_admin()
                or rec._is_project_admin()
            ):
                rec.allowed_employee_ids = HrEmployee.search([])
                continue

            # cari employee dari user login
            my_emp = HrEmployee.search([("user_id", "=", self.env.uid)], limit=1)
            if not my_emp:
                rec.allowed_employee_ids = False
                continue

            # ✅ include diri sendiri + subordinate
            rec.allowed_employee_ids = my_emp | rec._get_all_subordinates(my_emp)

    def _get_payroll_approval_groups(self):
        return [
            group
            for group in (
                self.env.ref("hr_payroll_community.group_hr_payroll_community_user", raise_if_not_found=False),
                self.env.ref("hr_wf_exit_clearance.group_payroll", raise_if_not_found=False),
            )
            if group
        ]

    def _get_payroll_notification_group_xml_id(self):
        return (
            "hr_payroll_community.group_hr_payroll_community_user"
            if self.env.ref("hr_payroll_community.group_hr_payroll_community_user", raise_if_not_found=False)
            else "hr_wf_exit_clearance.group_payroll"
        )

    @api.depends_context("uid")
    def _compute_can_payroll_approve(self):
        user_groups = self.env.user.groups_id
        payroll_groups = self._get_payroll_approval_groups()
        for rec in self:
            rec.can_payroll_approve = rec._is_super_admin() or any(group in user_groups for group in payroll_groups)

    def _get_all_subordinates(self, employee):
        """Return all direct + indirect subordinates of employee."""
        all_subs = self.env["hr.employee"]

        def recurse(current_employee):
            nonlocal all_subs
            children = self.env["hr.employee"].search([("parent_id", "=", current_employee.id)])
            for child in children:
                all_subs |= child
                recurse(child)

        recurse(employee)
        return all_subs

    @api.depends("submitted_at", "state")
    def _compute_sla_info(self):
        now = fields.Datetime.now()
        for rec in self:
            rec.sla_deadline = rec.submitted_at + timedelta(days=1) if rec.submitted_at else False
            if rec.state in ("done", "cancel"):
                rec.sla_status = "done" if rec.submitted_at else False
            elif rec.sla_deadline and now > rec.sla_deadline:
                rec.sla_status = "overdue"
            else:
                rec.sla_status = "on_time" if rec.submitted_at else False

    @api.depends("state")
    def _compute_approver_info(self):
        state_map = {
            "draft": _("Employee"),
            "logistics": _("Logistics"),
            "it": _("IT"),
            "scm": _("SCM"),
            "asset": _("Asset"),
            "admin_opex": _("Admin Operation/Opex"),
            "ga": _("GA"),
            "payroll": _("Payroll"),
            "ir": _("IR"),
            "done": _("Completed"),
            "cancel": _("Cancelled"),
        }
        for rec in self:
            rec.current_approver_name = state_map.get(rec.state, "")

    @api.depends("asset_deduction_amount", "admin_opex_deduction_amount", "ga_deduction_amount")
    def _compute_payroll_deduction_amounts(self):
        for rec in self:
            rec.payroll_base_deduction_amount = (
                (rec.asset_deduction_amount or 0.0)
                + (rec.admin_opex_deduction_amount or 0.0)
                + (rec.ga_deduction_amount or 0.0)
            )

    @api.onchange("asset_deduction_amount", "admin_opex_deduction_amount", "ga_deduction_amount")
    def _onchange_payroll_base_deduction_amount(self):
        for rec in self:
            if rec.state == "payroll" and not rec.payroll_final_deduction_amount:
                rec.payroll_final_deduction_amount = rec.payroll_base_deduction_amount

    # ====================================================
    # HELPERS
    # ====================================================
    def _notify_group(self, group_xml_id, message):
        """Notify all users in a group + Super Admin users."""
        group = self.env.ref(group_xml_id, raise_if_not_found=False)
        if group:
            for user in group.users:
                self.activity_schedule(
                    "mail.mail_activity_data_todo",
                    user_id=user.id,
                    summary=message,
                    note=_("Action required"),
                    date_deadline=fields.Date.to_string(date.today()),
                )

    def _notify_group_email(self, group_xml_id, subject, body_html):
        group = self.env.ref(group_xml_id, raise_if_not_found=False)
        if not group:
            return
        recipients = []
        for user in group.users:
            email = user.email or user.partner_id.email
            if email:
                recipients.append(email)
        if not recipients:
            return
        self.env["mail.mail"].sudo().create({
            "subject": subject,
            "body_html": body_html,
            "email_to": ",".join(sorted(set(recipients))),
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }).send()

    def _notify_next_group(self, group_xml_id, title):
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        for rec in self:
            subject = "%s - %s" % (title, rec.name)
            body = """
                Halo,<br/><br/>
                Exit Clearance berikut membutuhkan tindakan Anda:<br/>
                <strong>Reference:</strong> %(ref)s<br/>
                <strong>Employee:</strong> %(employee)s<br/>
                <strong>NIK:</strong> %(nik)s<br/>
                <strong>Status:</strong> %(status)s<br/><br/>
                Buka dokumen di sini:<br/>
                <a href="%(url)s">%(url)s</a><br/><br/>
                Regards,<br/>Odoo Workflow
            """ % {
                "ref": rec.name or "-",
                "employee": rec.employee_id.name or "-",
                "nik": rec.employee_nik or "-",
                "status": dict(rec._fields["state"].selection).get(rec.state, rec.state),
                "url": "%s/web#id=%s&model=hr.workflow.exit.clearance&view_type=form" % (base_url, rec.id),
            }
            rec._notify_group(group_xml_id, title)
            rec._notify_group_email(group_xml_id, subject, body)

    def _set_last_approver(self):
        self.write({"last_approver_id": self.env.user.id})

    def _get_latest_resign_workflow(self):
        self.ensure_one()
        return self.env["hr.workflow.resign"].search(
            [("employee_id", "=", self.employee_id.id)],
            order="create_date desc, id desc",
            limit=1,
        )

    def _format_paklaring_date(self, value):
        if not value:
            return "-"
        if isinstance(value, str):
            try:
                value = fields.Date.to_date(value)
            except Exception:
                return value
        month_names = {
            1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
            5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
            9: "September", 10: "Oktober", 11: "November", 12: "Desember",
        }
        return "%s %s %s" % (value.day, month_names.get(value.month, value.month), value.year)

    def _get_paklaring_template_path(self):
        self.ensure_one()
        module_root = Path(__file__).resolve().parents[1]
        is_hup = "HUP" in ((self.company_id.name or "").upper())
        filename = "paklaring_template_hup.docx" if is_hup else "paklaring_template_pmt.docx"
        return module_root / "static" / "templates" / filename

    def _get_paklaring_values(self):
        self.ensure_one()
        resign = self._get_latest_resign_workflow()
        employee = self.employee_id
        position_name = employee.x_position_job.display_name or employee.job_id.display_name or "-"
        birth_place = getattr(employee, "place_of_birth", False) or "-"
        birth_date = getattr(employee, "birthday", False)
        project_name = employee.x_project_name or employee.x_project_code or "-"
        remarks = "-"
        if resign:
            remarks = dict(resign._fields["reason_type"].selection).get(resign.reason_type, resign.reason_type or "-")
            if resign.reason_detail:
                remarks = "%s - %s" % (remarks, resign.reason_detail) if remarks and remarks != "-" else resign.reason_detail
        return {
            "Nomor_Paklaring": self.name or "-",
            "NAME": employee.name or "-",
            "NIK": self.employee_nik or "-",
            "POSITION": position_name,
            "Birth_Place": birth_place,
            "Birth_Date": self._format_paklaring_date(birth_date),
            "JOIN_DATE": self._format_paklaring_date(employee.x_date_joined),
            "Resign_Date": self._format_paklaring_date(self.resignation_date or self.clearance_date),
            "PROJECT": project_name,
            "Remarks": remarks or "-",
            "Tgl_Pembuatan_Paklaring": self._format_paklaring_date(fields.Date.today()),
            "*IR Input Number*": self.name or "-",
            "*NAMA LENGKAP KARYAWAN*": employee.name or "-",
            "*NIK Karyawan*": self.employee_nik or "-",
            "*Jabatan/Posisi*": position_name,
            "*Tempat Lahir*": birth_place,
            "*Tanggal Lahir*": self._format_paklaring_date(birth_date),
            "*Join Date*": self._format_paklaring_date(employee.x_date_joined),
            "*Last Date/Resign Date*": self._format_paklaring_date(self.resignation_date or self.clearance_date),
            "*Project*": project_name,
            "*Resignation Reason*": remarks or "-",
            "*Tanggal Generate Paklaring*": self._format_paklaring_date(fields.Date.today()),
        }

    def _replace_docx_placeholder_text(self, xml_text, placeholder, value):
        replacement = value or "-"
        xml_text = xml_text.replace(placeholder, replacement)
        split_pattern = r"(?:<[^>]+>)*".join(re.escape(char) for char in placeholder)
        return re.sub(split_pattern, replacement, xml_text)

    def _strip_docx_highlight(self, xml_text):
        xml_text = re.sub(r"<w:highlight[^>]*/>", "", xml_text)
        xml_text = re.sub(r"<w:shd\b[^>]*/>", "", xml_text)
        return xml_text

    def _generate_paklaring_docx(self):
        self.ensure_one()
        template_path = self._get_paklaring_template_path()
        if not template_path.exists():
            raise UserError(_("Paklaring template file not found: %s") % template_path)
        values = self._get_paklaring_values()
        ordered_values = sorted(values.items(), key=lambda item: len(item[0]), reverse=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "paklaring.docx"
            with ZipFile(template_path, "r") as zin, ZipFile(out_path, "w") as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename.startswith("word/") and item.filename.endswith(".xml"):
                        xml = data.decode("utf-8", "ignore")
                        for key, val in ordered_values:
                            xml = self._replace_docx_placeholder_text(xml, "«%s»" % key, val)
                        for key, val in ordered_values:
                            if key.startswith("*"):
                                xml = self._replace_docx_placeholder_text(xml, key, val)
                        xml = self._strip_docx_highlight(xml)
                        data = xml.encode("utf-8")
                    zout.writestr(item, data)
            return out_path.read_bytes()

    def _generate_paklaring_pdf(self):
        self.ensure_one()
        soffice_binary = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice_binary:
            raise UserError(
                _("LibreOffice is required to generate Paklaring PDF. Please install LibreOffice/soffice on the Odoo server.")
            )

        docx_content = self._generate_paklaring_docx()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            docx_path = tmpdir_path / "paklaring.docx"
            pdf_path = tmpdir_path / "paklaring.pdf"
            docx_path.write_bytes(docx_content)

            result = subprocess.run(
                [
                    soffice_binary,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(tmpdir_path),
                    str(docx_path),
                ],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0 or not pdf_path.exists():
                raise UserError(
                    _("Failed to convert Paklaring to PDF.\nStdout: %s\nStderr: %s")
                    % (result.stdout or "-", result.stderr or "-")
                )
            return pdf_path.read_bytes()

    def _get_paklaring_bcc(self):
        self.ensure_one()
        recipients = {
            "anistia.nur.utami@pmt.co.id",
            "edy.nugroho@pmt.co.id",
            "wahyu.arihta@pmt.co.id",
            "industrial.relationship@pmt.co.id",
        }
        region = ((self.employee_id.x_region_id.name or "") + " " + (self.employee_id.x_region_code or "")).upper()
        if "CWJ" in region:
            recipients.update({"linda.ws@pmt.co.id", "hr.regioncwj@pmt.co.id"})
        if "SUM" in region:
            recipients.update({"okseva.sinaga@pmt.co.id"})
        if "JABO" in region:
            recipients.update({"rina.febiani@pmt.co.id"})
        if "FOBO" in ((self.employee_id.x_project_name or "") + " " + (self.employee_id.x_project_code or "")).upper():
            recipients.update({"moza.aulia@pmt.co.id"})
        return sorted(recipients)

    def _send_paklaring_email(self):
        self.ensure_one()
        email_to = self._get_employee_notification_email()
        if not email_to:
            raise UserError(_("Employee does not have personal email, work email, or linked user email."))
        attachment = self.env["ir.attachment"].sudo().create({
            "name": self.paklaring_filename,
            "datas": self.paklaring_file,
            "type": "binary",
            "res_model": self._name,
            "res_id": self.id,
            "mimetype": "application/pdf",
        })
        body = """
            Dear Bapak/Ibu %(name)s (%(nik)s),<br/><br/>
            Dengan ini kami lampirkan Paklaring Bapak/Ibu. Jika terdapat ketidak sesuaian data mohon untuk menginfokan kepada kami dengan membalas email ini dan mohon digunakan sebagaimana mestinya.<br/><br/>
            Demikian, terima kasih.<br/><br/>
            Regards,<br/>
            Industrial Relation
        """ % {"name": self.employee_id.name or "-", "nik": self.employee_nik or "-"}
        self.env["mail.mail"].sudo().create({
            "subject": "Paklaring Bapak/Ibu %s (%s)" % (self.employee_id.name or "-", self.employee_nik or "-"),
            "body_html": body,
            "email_to": email_to,
            "email_cc": ",".join(self._get_paklaring_bcc()),
            "email_from": "no-reply@pmt.co.id",
            "attachment_ids": [(4, attachment.id)],
            "auto_delete": True,
        }).send()

    def _check_all_cleared(self, department):
        lines = self.env["exit.clearance.asset.line"].search([
            ("clearance_id", "=", self.id),
            ("department_type", "=", department),
            ("cleared", "=", False)
        ])
        if lines:
            raise UserError(_("Please clear all %s items before approval.") % department.capitalize())

    def _get_employee_cost_center_value(self):
        self.ensure_one()
        if self.employee_cost_center:
            return self.employee_cost_center
        project_code = (self.employee_id.x_project_code or "").strip().upper()
        return "sgna" if project_code in {"HP 00001", "PP 00001"} else "cogs"

    def _get_employee_notification_email(self):
        self.ensure_one()
        employee = self.employee_id
        return employee.x_personal_email or employee.work_email or (employee.user_id.email if employee.user_id else False)

    def action_notify_employee_opex(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")

        for rec in self:
            if rec.state not in ("admin_opex", "payroll"):
                raise UserError(_("Employee deduction notification can only be sent during Admin Operation/Opex or Payroll step."))
            if not rec._is_super_admin() and self.env.ref("hr_wf_exit_clearance.group_opex") not in self.env.user.groups_id:
                raise UserError(_("Only Opex or Super Admin can send this notification."))

            email_to = rec._get_employee_notification_email()
            if not email_to:
                raise UserError(_("Employee does not have personal email, work email, or linked user email."))

            record_url = f"{base_url}/web#id={rec.id}&model=hr.workflow.exit.clearance&view_type=form"
            subject = f"Exit Clearance - Opex Clearance Required - {rec.name}"
            body = f"""
            Halo <strong>{rec.employee_id.name}</strong>,<br/><br/>
            Exit Clearance Anda masih memiliki pending deduction yang harus diselesaikan sebelum workflow dapat lanjut ke IR dan Paklaring.<br/><br/>
            <strong>Nomor Exit Clearance:</strong> {rec.name or '-'}<br/>
            <strong>NIK:</strong> {rec.employee_id.x_nik_karyawan or '-'}<br/>
            <strong>Project:</strong> {rec.employee_id.x_project_code or '-'}<br/>
            <strong>Cost Center:</strong> {dict(rec._fields['employee_cost_center'].selection).get(rec.employee_cost_center, rec.employee_cost_center or '-')}<br/>
            <strong>Asset Deduction:</strong> {rec.asset_deduction_amount or 0.0} {rec.currency_id.name or ''}<br/>
            <strong>Asset Remarks:</strong><br/>{rec.asset_deduction_remarks or '-'}<br/><br/>
            <strong>Admin Operation/Opex Deduction:</strong> {rec.admin_opex_deduction_amount or 0.0} {rec.currency_id.name or ''}<br/>
            <strong>Admin Operation/Opex Remarks:</strong><br/>{rec.admin_opex_deduction_remarks or '-'}<br/><br/>
            <strong>GA Deduction:</strong> {rec.ga_deduction_amount or 0.0} {rec.currency_id.name or ''}<br/>
            <strong>GA Remarks:</strong><br/>{rec.ga_deduction_remarks or '-'}<br/><br/>
            <strong>Payroll Final Deduction:</strong> {rec.payroll_final_deduction_amount or rec.payroll_base_deduction_amount or 0.0} {rec.currency_id.name or ''}<br/>
            Mohon segera selesaikan pending deduction tersebut. Setelah dinyatakan clear, Exit Clearance dapat dilanjutkan.<br/><br/>
            Anda dapat membuka Exit Clearance <a href="{record_url}" target="_blank">di sini</a>.<br/><br/>
            Terima kasih,<br/>
            Sistem Odoo Exit Clearance Workflow
            """

            try:
                self.env["mail.mail"].sudo().create({
                    "subject": subject,
                    "body_html": body,
                    "email_to": email_to,
                    "email_from": "no-reply@pmt.co.id",
                    "auto_delete": True,
                }).send()
                rec.message_post(
                    body=rec._wf_message_with_timestamp(_("Deduction notification sent to employee: %s") % email_to),
                    subtype_xmlid="mail.mt_note",
                )
            except Exception as exc:
                _logger.warning("Failed sending deduction notification for %s: %s", rec.name, exc)
                raise UserError(_("Failed sending deduction notification: %s") % exc)

        return True

    def _auto_populate_assets(self):
        """Auto-populate asset lines for Logistics and IT based on employee assets and vehicles"""
        for rec in self:
            employee = rec.employee_id

            # Fetch assets and vehicles
            assets = rec.env["fixed.asset.upload.line"].search([("responsible_id", "=", employee.id)])
            vehicles = rec.env["vehicle.data"].search([("employee_id", "=", employee.id)])

            # Logistics: include all physical and vehicle items
            for asset in assets:
                rec.env["exit.clearance.asset.line"].create({
                    "clearance_id": rec.id,
                    "name": asset.name,
                    "model_reference": f"fixed.asset.upload.line,{asset.id}",
                    "department_type": "logistics",
                })
            for veh in vehicles:
                rec.env["exit.clearance.asset.line"].create({
                    "clearance_id": rec.id,
                    "name": veh.plat_no,
                    "model_reference": f"vehicle.data,{veh.id}",
                    "department_type": "logistics",
                })

            # IT: Only IT-related items (based on asset category)
            it_assets = assets.filtered(lambda a: a.category_id and "IT" in a.category_id.name.upper())
            for it in it_assets:
                rec.env["exit.clearance.asset.line"].create({
                    "clearance_id": rec.id,
                    "name": it.name,
                    "model_reference": f"fixed.asset.upload.line,{it.id}",
                    "department_type": "it",
                })

            # GA placeholder
            rec.env["exit.clearance.asset.line"].create({
                "clearance_id": rec.id,
                "name": "Office ID / Access Card",
                "department_type": "ga",
            })
            rec.env["exit.clearance.asset.line"].create({
                "clearance_id": rec.id,
                "name": "Uniform or Other Office Property",
                "department_type": "ga",
            })

    # ====================================================
    # WORKFLOW ACTIONS
    # ====================================================
    def action_submit(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )

        ir_group = self.env.ref("hr_wf_kontrak.group_ir", raise_if_not_found=False)

        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only draft records can be submitted."))

            is_ir_user = (ir_group and ir_group in self.env.user.groups_id) or rec._is_super_admin()

            if is_ir_user:
                rec._auto_populate_assets()

                rec.env["exit.clearance.asset.line"].search([
                    ("clearance_id", "=", rec.id)
                ]).write({"cleared": True})

                rec.write({
                    "logistics_approved": True,
                    "it_approved": True,
                    "scm_approved": True,
                    "asset_approved": True,
                    "admin_opex_approved": True,
                    "ga_approved": True,
                    "payroll_approved": True,
                    "submitted_at": fields.Datetime.now(),
                    "last_approver_id": self.env.user.id,
                    "state": "ir",
                })

                rec._notify_next_group("hr_wf_kontrak.group_ir", _("Exit Clearance - IR Final Approval Required"))
                rec._notify_group_super_admin(_("Exit Clearance Submitted by IR — Auto Cleared to IR Final"))
            else:
                rec.write({"state": "logistics", "submitted_at": fields.Datetime.now(), "last_approver_id": self.env.user.id})
                rec._auto_populate_assets()
                rec._notify_next_group("hr_wf_mpd.group_logistics", _("Exit Clearance - Logistics Approval Required"))
                rec._notify_group_super_admin(_("Exit Clearance Submitted — Awaiting Logistics Approval"))

    def action_logistics_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_mpd.group_logistics") not in self.env.user.groups_id:
                raise UserError(_("Only Logistics or Super Admin can approve this step."))
            if not rec.logistics_attachment:
                raise UserError(_("Please upload the logistics attachment before approval."))
            rec._check_all_cleared("logistics")
        self.write({"logistics_approved": True, "last_approver_id": self.env.user.id, "state": "it"})
        self._notify_next_group("hr_wf_mpd.group_it", _("Exit Clearance - IT Approval Required"))
        self._notify_group_super_admin(_("Logistics Approved — Sent to IT"))

    def action_it_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_mpd.group_it") not in self.env.user.groups_id:
                raise UserError(_("Only IT or Super Admin can approve this step."))
            rec._check_all_cleared("it")
        self.write({"it_approved": True, "last_approver_id": self.env.user.id, "state": "scm"})
        self._notify_next_group("hr_wf_exit_clearance.group_scm", _("Exit Clearance - SCM Approval Required"))
        self._notify_group_super_admin(_("IT Approved — Sent to SCM"))

    def action_scm_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_exit_clearance.group_scm") not in self.env.user.groups_id:
                raise UserError(_("Only SCM or Super Admin can approve this step."))
        self.write({"scm_approved": True, "last_approver_id": self.env.user.id, "state": "asset"})
        self._notify_next_group("hr_wf_exit_clearance.group_asset", _("Exit Clearance - Asset Approval Required"))
        self._notify_group_super_admin(_("SCM Approved — Sent to Asset"))

    def action_asset_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_exit_clearance.group_asset") not in self.env.user.groups_id:
                raise UserError(_("Only Asset or Super Admin can approve this step."))
            if rec.asset_deduction_amount and rec.asset_deduction_amount > 0 and not rec.asset_deduction_remarks:
                raise UserError(_("Please fill Asset Deduction Remarks when Asset Deduction Amount is greater than zero."))
        self.write({"asset_approved": True, "last_approver_id": self.env.user.id, "state": "admin_opex"})
        self._notify_next_group("hr_wf_exit_clearance.group_opex", _("Exit Clearance - Admin Operation/Opex Approval Required"))
        self._notify_group_super_admin(_("Asset Approved — Sent to Admin Operation/Opex"))

    def action_admin_opex_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_exit_clearance.group_opex") not in self.env.user.groups_id:
                raise UserError(_("Only Admin Operation/Opex or Super Admin can approve this step."))
            if rec.admin_opex_deduction_amount and rec.admin_opex_deduction_amount > 0 and not rec.admin_opex_deduction_remarks:
                raise UserError(_("Please fill Admin Operation/Opex Remarks when deduction amount is greater than zero."))
        self.write({"admin_opex_approved": True, "last_approver_id": self.env.user.id, "state": "ga"})
        self._notify_next_group("hr_wf_reimbursement.group_ga", _("Exit Clearance - GA Approval Required"))
        self._notify_group_super_admin(_("Admin Operation/Opex Approved — Sent to GA"))

    def action_ga_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_reimbursement.group_ga") not in self.env.user.groups_id:
                raise UserError(_("Only GA or Super Admin can approve this step."))
            rec._check_all_cleared("ga")
            if rec.ga_deduction_amount and rec.ga_deduction_amount > 0 and not rec.ga_deduction_remarks:
                raise UserError(_("Please fill GA Deduction Remarks when GA Deduction Amount is greater than zero."))
        self.write({"ga_approved": True, "last_approver_id": self.env.user.id, "state": "payroll"})
        self._notify_next_group(self._get_payroll_notification_group_xml_id(), _("Exit Clearance - Payroll Approval Required"))
        self._notify_group_super_admin(_("GA Approved — Sent to Payroll"))

    def action_payroll_approve(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        payroll_groups = self._get_payroll_approval_groups()
        for rec in self:
            if not rec._is_super_admin() and not any(group in self.env.user.groups_id for group in payroll_groups):
                raise UserError(_("Only Payroll or Super Admin can approve this step."))
            if rec.payroll_final_deduction_amount and rec.payroll_final_deduction_amount > 0 and not rec.payroll_deduction_remarks:
                raise UserError(_("Please fill Payroll Deduction Remarks when final deduction is greater than zero."))
            if not rec.payroll_final_deduction_amount and rec.payroll_base_deduction_amount:
                rec.payroll_final_deduction_amount = rec.payroll_base_deduction_amount
        self.write({"payroll_approved": True, "last_approver_id": self.env.user.id, "state": "ir"})
        self._notify_next_group("hr_wf_kontrak.group_ir", _("Exit Clearance - IR Final Approval Required"))
        self._notify_group_super_admin(_("Payroll Approved — Sent to IR"))

    def action_ir_finalize(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        for rec in self:
            if not rec._is_super_admin() and self.env.ref("hr_wf_kontrak.group_ir") not in self.env.user.groups_id:
                raise UserError(_("Only IR or Super Admin can finalize."))
        self.write({"ir_approved": True, "last_approver_id": self.env.user.id, "state": "done"})

        # Notify employee
        if self.employee_id.user_id:
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                user_id=self.employee_id.user_id.id,
                summary=_("Exit Clearance Completed — Await Paklaring"),
                note=_("You will receive your Paklaring soon"),
                date_deadline=fields.Date.to_string(date.today()),
            )
        self._notify_group_super_admin(_("IR Finalized — Exit Clearance Completed"))

    def action_cancel(self):
        self = self.with_context(
            mail_notify_force_send=False,
            mail_create_nosubscribe=True,
            mail_auto_subscribe_no_notify=True,
            mail_activity_automation_skip=True,
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Cancel Exit Clearance"),
            "res_model": "hr.workflow.exit.clearance.cancel.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_exit_id": self.id},
        }

    # ====================================================
    # SEND PAKLARING
    # ====================================================
    def action_generate_and_send_paklaring(self):
        self.ensure_one()
        if self.state not in ("ir", "done"):
            raise UserError(_("Paklaring can only be generated from IR or Completed state."))
        if not self._is_super_admin() and self.env.ref("hr_wf_kontrak.group_ir") not in self.env.user.groups_id:
            raise UserError(_("Only IR or Super Admin can generate and send Paklaring."))
        content = self._generate_paklaring_pdf()
        self.write({
            "paklaring_file": base64.b64encode(content),
            "paklaring_filename": "Paklaring - %s (%s).pdf" % (self.employee_id.name or "-", self.employee_nik or "-"),
            "paklaring_generated_at": fields.Datetime.now(),
            "last_approver_id": self.env.user.id,
            "ir_approved": True,
            "state": "done",
        })
        self._send_paklaring_email()
        self.paklaring_sent = True
        self.message_post(
            body=self._wf_message_with_timestamp(_("IR generated and sent Paklaring to employee.")),
            subtype_xmlid="mail.mt_note",
        )
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Paklaring Sent"),
                "message": _("Paklaring successfully generated and sent to employee."),
                "sticky": False,
                "type": "success",
            }
        }


    def action_send_paklaring_gd(self):
        """Send Paklaring Letter to GreatDayHR using selected template."""
        self.ensure_one()

        # 0. VALIDATION
        if not self.employee_id.x_nik_karyawan:
            raise UserError(_("Employee NIK (x_nik_karyawan) is required for GreatDayHR sync."))
        
        if not self.paklaring_template_id:
            raise UserError(_("Please choose a Paklaring Letter Template first."))

        template_code = self.paklaring_template_id.template_code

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
                "PAYROLLPATH": "https://payroll.greatdayhr.com"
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
                "tokenFCM": ""
            },
            "keep": True,
            "versionApps": {
                "code": "",
                "number": ""
            },
            "language": "en",
            "ssoAuthCode": False,
            "ssoTAM": False
        }


        login_headers = {
            "Content-Type": "application/json",
            "X-Gd-Params": self.env["hr.greatday.connector"]._generate_x_gd_params(payload_login),
        }
        login_res = requests.post(login_url, json=payload_login, headers=login_headers)
        if login_res.status_code not in (200, 201):
            raise UserError(_("GreatDay Login Failed: %s") % login_res.text)

        login_json = login_res.json()
        auth_token = login_json.get("id")
        if not auth_token:
            raise UserError(_("GreatDay Login Failed – Missing token."))
        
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

        # =========================================================
        # 2. GENERATE LETTER IN GREATDAY
        # =========================================================
        gen_url = "https://enterprise3.greatdayhr.com/letter-template/parseTemplate?=null"

        payload_generate = {
            "templateCode": template_code,
            "empIds": [self.employee_id.x_id_gd],
            # "notes": self.reason or "",
            "signeeIds": [],
            "numberingPatternId": "-",
            "dueDate": fields.Date.today().strftime("%Y-%m-%d")
        }

        sha1_hash_generate = generate_x_gd_params(payload_generate)

        headers = {"Authorization": auth_token, "Content-Type": "application/json","X-Gd-Params":sha1_hash_generate}

        # ---------------------------
        # FIRST ATTEMPT
        # ---------------------------
        gen_res = requests.post(gen_url, json=payload_generate, headers=headers)

        # ---------------------------
        # CHECK ERROR
        # ---------------------------
        need_retry = False

        if gen_res.status_code not in (200, 201):
            try:
                msg = gen_res.json().get("message", "")
            except:
                msg = gen_res.text or ""

            # GD standard error "sorry something went wrong"
            if "something went wrong" in msg.lower() or "general-" in msg:
                need_retry = True

        # ---------------------------
        # RETRY LOGIC (switch company)
        # ---------------------------
        if need_retry:
            # Call your helper function
            self._gd_switch_company(auth_token, company_id=self._gd_letter_company_id(self.paklaring_template_id.name))

            # Retry parseTemplate
            gen_res = requests.post(gen_url, json=payload_generate, headers=headers)


        # ---------------------------
        # FINAL VALIDATION
        # ---------------------------
        if gen_res.status_code not in (200, 201):
            raise UserError(f"Failed to generate letter: {gen_res.text}")

        # =========================================================
        # 3. GET GENERATED LETTER ID (seqId)
        # =========================================================
        history_url = "https://enterprise3.greatdayhr.com/letter-template/getTemplateHistory?page=1&limit=20"

        hist_payload = {
            "search": "",
            "generatedBy": "",
            "startDate": "",
            "endDate": "",
            "status": "",
        }

        sha1_hash_hist = generate_x_gd_params(hist_payload)

        hist_res = requests.post(
            history_url,
            json=hist_payload,
            headers={"Authorization": auth_token, "Content-Type": "application/json","X-Gd-Params":sha1_hash_hist}
        )

        if hist_res.status_code not in (200, 201):
            raise UserError(_("Failed to fetch generated Paklaring history: %s") % hist_res.text)

        hist_json = hist_res.json()
        data_list = hist_json.get("data", [])

        if not data_list:
            raise UserError(_("No generated Paklaring found in GreatDay history."))

        header_id = data_list[0].get("seqId")
        if not header_id:
            raise UserError(_("Missing seqId from GreatDay response."))

        # =========================================================
        # 4. PUBLISH LETTER
        # =========================================================
        publish_url = "https://enterprise3.greatdayhr.com/letter-template/publishAll?=null"

        payload_publish = {
            "templateCode": template_code,
            "headerId": header_id,
            "reason": "Please review your Paklaring Letter.",
        }

        sha1_hash_publish = generate_x_gd_params(payload_publish)

        publish_res = requests.put(
            publish_url,
            json=payload_publish,
            headers={"Authorization": auth_token, "Content-Type": "application/json","X-Gd-Params":sha1_hash_publish}
        )

        if publish_res.status_code not in (200, 201):
            raise UserError(_("Failed to publish Paklaring: %s") % publish_res.text)

        # =========================================================
        # 5. SUCCESS HANDLING
        # =========================================================
        # self.message_post(body=_("📄 Paklaring sent to GreatDayHR successfully."))
        self.paklaring_sent = True

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Paklaring Sent"),
                "message": _("Paklaring successfully sent to GreatDayHR."),
                "sticky": False,
                "type": "success",
            }
        }
    
    def _gd_switch_company(self, auth_token, company_id=None, session=None):
        session = session or requests.Session()
        self.ensure_one()
        if not company_id:
            company_id = self._gd_letter_company_id(self.paklaring_template_id.name)


        switch_url = f"https://enterprise3.greatdayhr.com/auth/switchCompany?companyId={company_id}"
        return session.get(
            switch_url,
            headers={"Authorization": auth_token},
            timeout=30,
        )
