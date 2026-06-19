# -*- coding: utf-8 -*-
from urllib.parse import quote

from odoo import api, fields, models, _
from odoo.exceptions import RedirectWarning, UserError


class HrApplicant(models.Model):
    _inherit = "hr.applicant"

    mpp_position_line_id = fields.Many2one(
        "project.master.position.line",
        string="MPP Position Line",
        compute="_compute_mpp_links",
        store=True,
        readonly=True,
    )
    mpp_project_id = fields.Many2one(
        "project.master",
        string="MPP Project",
        compute="_compute_mpp_links",
        store=True,
        readonly=True,
    )
    mpp_currency_id = fields.Many2one(
        related="mpp_project_id.mpp_currency_id",
        string="MPP Currency",
        store=True,
        readonly=True,
    )
    mpp_salary_cost = fields.Float(
        string="Applicant Cost",
        tracking=True,
        help="Cost or salary amount used for MPP budget validation.",
    )
    mpp_gross_budget_per_head = fields.Monetary(
        related="mpp_position_line_id.gross_budget_per_head",
        string="MPP Gross Budget / Head",
        currency_field="mpp_currency_id",
        readonly=True,
        store=True,
        help="Informational gross budget from MPP position line.",
    )
    recruitment_external_id = fields.Many2one("hr.recruitment.external", copy=False, readonly=True)
    recruitment_form_url = fields.Char(copy=False, readonly=True)
    mpp_can_prepare_recruitment_form = fields.Boolean(compute="_compute_mpp_can_prepare_recruitment_form")
    mpp_show_salary_cost = fields.Boolean(compute="_compute_mpp_show_salary_cost")
    mpp_reserved_amount = fields.Float(copy=False)
    mpp_budget_state = fields.Selection(
        [
            ("none", "Not Reserved"),
            ("reserved", "Reserved"),
            ("consumed", "Consumed"),
            ("released", "Released"),
        ],
        default="none",
        tracking=True,
        copy=False,
    )

    @api.depends("job_id")
    def _compute_mpp_links(self):
        line_model = self.env["project.master.position.line"]
        for rec in self:
            line = line_model.search([("job_post_id", "=", rec.job_id.id)], limit=1) if rec.job_id else False
            rec.mpp_position_line_id = line
            rec.mpp_project_id = line.project_id if line else False

    @api.depends("stage_id")
    def _compute_mpp_show_salary_cost(self):
        for rec in self:
            rec.mpp_show_salary_cost = rec._is_stage(rec.stage_id, "second interview & test kompetensi")

    @api.depends("stage_id")
    def _compute_mpp_can_prepare_recruitment_form(self):
        for rec in self:
            rec.mpp_can_prepare_recruitment_form = rec._is_stage(rec.stage_id, "contract proposal")

    @staticmethod
    def _normalize_stage_name(name):
        return " ".join((name or "").strip().lower().replace("-", " ").replace("_", " ").split())

    def _is_stage(self, stage, expected_name):
        self.ensure_one()
        return self._normalize_stage_name(stage.name if stage else False) == self._normalize_stage_name(expected_name)

    def _find_stage_by_name(self, stage_name, job=None):
        domain = [("name", "ilike", stage_name)]
        if job:
            domain = ["|", ("job_ids", "=", False), ("job_ids", "=", job.id)] + domain
        return self.env["hr.recruitment.stage"].search(domain, order="sequence,id", limit=1)

    def _get_mpp_amount(self, vals=None):
        self.ensure_one()
        vals = vals or {}
        return (
            vals.get("mpp_salary_cost")
            or self.mpp_salary_cost
            or vals.get("salary_proposed")
            or self.salary_proposed
        )

    def _get_mpp_reservation_amount(self, vals=None):
        self.ensure_one()
        vals = vals or {}
        manual_amount = vals.get("mpp_reserved_amount")
        if manual_amount is None:
            manual_amount = self.mpp_reserved_amount
        if manual_amount:
            return manual_amount
        monthly_amount = self._get_mpp_amount(vals=vals)
        if not monthly_amount:
            return 0.0
        return self.mpp_position_line_id._get_budget_commitment_amount(monthly_amount)

    def _has_approved_gross_budget(self, amount):
        self.ensure_one()
        return bool(self.env["mpp.overbudget.request"].search([
            ("applicant_id", "=", self.id),
            ("request_scope", "=", "gross"),
            ("state", "=", "approved"),
            ("requested_cost", ">=", amount),
        ], limit=1))

    def _check_mpp_gross_budget(self, amount):
        self.ensure_one()
        gross_budget = self.mpp_gross_budget_per_head or 0.0
        if not gross_budget or amount <= gross_budget:
            return
        if self._has_approved_gross_budget(amount):
            return
        action = self.env.ref("mpp_project_budget.action_mpp_gross_overbudget_wizard").id
        raise RedirectWarning(
            _(
                "This applicant exceeds the MPP gross budget per head.\n"
                "Gross Budget / Head: %.2f\n"
                "Requested Applicant Cost: %.2f\n"
                "Over Gross Budget By: %.2f"
            ) % (gross_budget, amount, amount - gross_budget),
            action,
            _("Gross Budget Decision"),
            {"default_applicant_id": self.id},
        )

    def _reserve_mpp_budget(self, vals=None):
        for rec in self:
            if rec.mpp_budget_state == "reserved":
                continue
            if not rec.mpp_position_line_id:
                continue
            monthly_amount = rec._get_mpp_amount(vals=vals)
            if not monthly_amount:
                raise UserError(_("Set Applicant Cost before moving from Second Interview to Contract Proposal."))
            rec._check_mpp_gross_budget(monthly_amount)
            amount = rec._get_mpp_reservation_amount(vals=vals)
            if not amount:
                raise UserError(_("Set MPP Reserved Amount or Applicant Cost before moving to Contract Proposal."))
            if rec.mpp_project_id.mpp_available_budget < amount or rec.mpp_position_line_id.available_budget < amount:
                action = rec.env.ref("mpp_project_budget.action_mpp_overbudget_wizard").id
                raise RedirectWarning(
                    rec.mpp_project_id._get_overbudget_message(amount, line=rec.mpp_position_line_id),
                    action,
                    _("Over Budget Decision"),
                    {"default_applicant_id": rec.id},
                )
            rec.mpp_position_line_id._check_budget_available(amount)
            rec.write({
                "mpp_reserved_amount": amount,
                "mpp_budget_state": "reserved",
            })

    def _consume_mpp_budget(self):
        for rec in self:
            if rec.mpp_budget_state == "consumed" or not rec.mpp_position_line_id:
                continue
            if rec.mpp_budget_state == "none":
                rec._reserve_mpp_budget()
            rec.write({"mpp_budget_state": "consumed"})

    def _release_mpp_budget(self):
        for rec in self:
            if rec.mpp_budget_state not in ("reserved", "consumed"):
                continue
            rec.write({
                "mpp_budget_state": "released",
                "mpp_reserved_amount": 0.0,
            })

    def _handle_mpp_stage_change(self, old_stage, new_stage, vals=None):
        self.ensure_one()
        was_second = self._is_stage(old_stage, "second interview & test kompetensi")
        now_contract = self._is_stage(new_stage, "contract proposal")
        left_contract = self._is_stage(old_stage, "contract proposal") and not self._is_stage(new_stage, "contract proposal")

        if was_second and now_contract:
            self._reserve_mpp_budget(vals=vals)
            return
        if left_contract and not self.date_closed:
            self._release_mpp_budget()

    def _prepare_recruitment_external_vals(self):
        self.ensure_one()
        recruiter_employee = False
        if self.user_id:
            recruiter_employee = self.env["hr.employee"].search([("user_id", "=", self.user_id.id)], limit=1)
        if not recruiter_employee and self.mpp_position_line_id and self.mpp_position_line_id.recruiter_id:
            recruiter_employee = self.mpp_position_line_id.recruiter_id
        if not recruiter_employee and self.recruitment_external_id and self.recruitment_external_id.recruiter_id:
            recruiter_employee = self.recruitment_external_id.recruiter_id
        if not recruiter_employee:
            raise UserError(_("Recruiter is not set. Please set recruiter on the applicant or MPP position line before sending the recruitment form."))
        return {
            "applicant_id": self.id,
            "name": self.partner_name or (self.candidate_id.partner_name if self.candidate_id else False),
            "email": self.email_from,
            "phone": self.partner_phone,
            "recruiter_id": recruiter_employee.id if recruiter_employee else False,
            "position": self.job_id.id,
            "designation_id": self.mpp_position_line_id.designation_id.id if self.mpp_position_line_id.designation_id else False,
            "department": self.department_id.name if self.department_id else False,
            "project": self.mpp_project_id.project_name if self.mpp_project_id else False,
            "region": self.mpp_project_id.mpp_region_id.name if self.mpp_project_id and self.mpp_project_id.mpp_region_id else False,
            "mpp_project_id": self.mpp_project_id.id,
            "mpp_position_line_id": self.mpp_position_line_id.id,
            "mpp_salary_offer": self.mpp_salary_cost or self.salary_proposed,
        }

    def action_prepare_recruitment_form(self):
        self.ensure_one()
        if not self._is_stage(self.stage_id, "contract proposal"):
            raise UserError(_("Recruitment form can only be prepared when applicant is in Contract Proposal stage."))

        vals = self._prepare_recruitment_external_vals()
        if self.recruitment_external_id:
            recruitment_form = self.recruitment_external_id
            recruitment_form.write(vals)
        else:
            recruitment_form = self.env["hr.recruitment.external"].create(vals)
            self.recruitment_external_id = recruitment_form

        recruitment_form._ensure_access_token()
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        recruiter_nik = recruitment_form.recruiter_id.x_nik_karyawan or ""
        params = ["access_token=%s" % recruitment_form.access_token]
        if recruiter_nik:
            params.append("recruiter_nik=%s" % recruiter_nik)
        form_url = "%s/recruitment/apply?%s" % (base_url, "&".join(params))
        self.recruitment_form_url = form_url

        return {
            "type": "ir.actions.act_url",
            "url": form_url,
            "target": "new",
        }

    def _ensure_recruitment_form_url(self):
        self.ensure_one()
        if not self.recruitment_form_url or not self.recruitment_external_id:
            self.action_prepare_recruitment_form()
            self.invalidate_recordset(["recruitment_form_url", "recruitment_external_id"])
        if not self.recruitment_form_url:
            raise UserError(_("Recruitment form URL could not be generated."))
        return self.recruitment_form_url

    def action_send_recruitment_form_email(self):
        self.ensure_one()
        if not self.email_from:
            raise UserError(_("Applicant email is empty."))
        form_url = self._ensure_recruitment_form_url()
        mail_subject = "Form Recruitment PMT - %s" % (self.partner_name or self.name or "Applicant")
        mail_body = """
        Halo %s,<br/><br/>
        Terima kasih telah melanjutkan proses recruitment di PMT.<br/><br/>
        Silakan lengkapi <strong>Form Recruitment PMT</strong> melalui tautan berikut:<br/>
        <a href="%s">%s</a><br/><br/>
        Mohon pastikan seluruh data diisi dengan lengkap dan benar agar proses recruitment dapat dilanjutkan.<br/><br/>
        Jika ada pertanyaan, silakan hubungi tim Recruitment PMT.<br/><br/>
        Salam,<br/>
        Tim Recruitment PMT
        """ % (
            self.partner_name or self.name or "Kandidat",
            form_url,
            form_url,
        )
        mail_values = {
            "subject": mail_subject,
            "body_html": mail_body,
            "email_to": self.email_from,
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }
        self.env["mail.mail"].sudo().create(mail_values).send()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Email Sent"),
                "message": _("Recruitment form link has been sent to the applicant email."),
                "type": "success",
                "sticky": False,
            },
        }

    def action_send_recruitment_form_whatsapp(self):
        self.ensure_one()
        if not self.partner_phone:
            raise UserError(_("Applicant phone number is empty."))
        form_url = self._ensure_recruitment_form_url()
        phone = "".join(ch for ch in self.partner_phone if ch.isdigit())
        if phone.startswith("0"):
            phone = "62%s" % phone[1:]
        message = quote(
            "Halo %s, silakan lengkapi Form Recruitment PMT melalui link berikut: %s"
            % (self.partner_name or self.name or "Kandidat", form_url)
        )
        return {
            "type": "ir.actions.act_url",
            "url": "https://wa.me/%s?text=%s" % (phone, message),
            "target": "new",
        }

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec, vals in zip(records, vals_list):
            new_stage = rec.stage_id
            if rec._is_stage(new_stage, "contract proposal"):
                rec._reserve_mpp_budget(vals=vals)
        return records

    def write(self, vals):
        previous_stages = {rec.id: rec.stage_id for rec in self}
        previous_closed = {rec.id: rec.date_closed for rec in self}
        res = super().write(vals)
        for rec in self:
            rec._handle_mpp_stage_change(previous_stages.get(rec.id), rec.stage_id, vals=vals)
            if rec.date_closed and not previous_closed.get(rec.id) and rec.mpp_position_line_id:
                rec._consume_mpp_budget()
        return res
