from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

class ProjectMasterPositionLine(models.Model):
    _name = "project.master.position.line"
    _description = "Project Master Position Line"
    _order = "project_id, sequence, id"

    sequence = fields.Integer(default=10)
    project_id = fields.Many2one("project.master", required=True, ondelete="cascade")
    currency_id = fields.Many2one(related="project_id.mpp_currency_id", store=True)
    duration_months = fields.Integer(related="project_id.mpp_duration_months", store=True, readonly=True)
    name = fields.Char(string="Requirement", compute="_compute_name", store=True)
    department_id = fields.Many2one("hr.department", required=True)
    designation_id = fields.Many2one("hr.designation", string="Designation")
    job_id = fields.Many2one("hr.job", string="Position", required=True)
    job_post_id = fields.Many2one("hr.job", string="Recruitment Job Post", copy=False, readonly=True)
    recruiter_id = fields.Many2one("hr.employee", string="Recruiter")
    employment_type = fields.Selection(
        [
            ("contract", "Contract"),
            ("permanent", "Permanent"),
            ("freelance", "Freelance"),
        ],
        default="contract",
        required=True,
    )
    requested_qty = fields.Integer(default=1, required=True)
    line_sla_days = fields.Integer(
        string="SLA (Days)",
        default=30,
        help="Target number of days to fill this manpower requirement after recruitment starts.",
    )
    recruitment_start_date = fields.Date(string="Recruitment Start Date", copy=False)
    line_sla_deadline = fields.Date(string="SLA Deadline", compute="_compute_recruitment_metrics", store=True)
    line_filled_date = fields.Date(string="Filled Date", compute="_compute_recruitment_metrics", store=True)
    replacement_sla_days = fields.Integer(
        string="Replacement SLA (Days)",
        copy=False,
        help="Target number of days to hire a replacement after a previously fulfilled employee resigns.",
    )
    replacement_start_date = fields.Date(string="Replacement Start Date", copy=False)
    replacement_sla_deadline = fields.Date(string="Replacement SLA Deadline", compute="_compute_recruitment_metrics", store=True)
    replacement_filled_date = fields.Date(string="Replacement Filled Date", compute="_compute_recruitment_metrics", store=True)
    replacement_sla_status = fields.Selection(
        [
            ("not_started", "Not Started"),
            ("on_track", "On Track"),
            ("warning", "Near SLA"),
            ("overdue", "Over SLA"),
            ("fulfilled", "Fulfilled"),
        ],
        string="Replacement SLA Status",
        compute="_compute_recruitment_metrics",
        store=True,
    )
    replacement_sla_days_remaining = fields.Integer(
        string="Replacement SLA Remaining",
        compute="_compute_recruitment_metrics",
        store=True,
    )
    replacement_sla_overdue_days = fields.Integer(
        string="Replacement SLA Overdue",
        compute="_compute_recruitment_metrics",
        store=True,
    )
    hired_qty = fields.Integer(compute="_compute_recruitment_metrics", store=True)
    reserved_qty = fields.Integer(compute="_compute_recruitment_metrics", store=True)
    fulfilled_qty = fields.Integer(compute="_compute_recruitment_metrics", store=True)
    searching_qty = fields.Integer(
        string="Still Searching",
        compute="_compute_recruitment_metrics",
        store=True,
        help="Open manpower demand that is not yet hired and not yet in progress.",
    )
    fulfillment_state = fields.Selection(
        [
            ("not_started", "Not Started"),
            ("in_progress", "In Progress"),
            ("fulfilled", "Fulfilled"),
        ],
        compute="_compute_recruitment_metrics",
        store=True,
        string="Fulfillment Status",
    )
    need_hiring_status = fields.Selection(
        [
            ("need_hiring", "Need Hiring"),
            ("fulfilled", "Fulfilled"),
        ],
        compute="_compute_recruitment_metrics",
        store=True,
        string="Need Hiring",
    )
    budget_per_head = fields.Monetary(required=True, currency_field="currency_id", string="Budget per Head / Month")
    gross_budget_per_head = fields.Monetary(
        string="Gross Budget per Head / Month",
        currency_field="currency_id",
        help="Informational gross budget target for recruiters. This does not enforce reservation/consumption amounts.",
    )
    monthly_budget = fields.Monetary(compute="_compute_budget_totals", store=True, currency_field="currency_id")
    total_budget = fields.Monetary(compute="_compute_budget_totals", store=True, currency_field="currency_id")
    reserved_budget = fields.Monetary(compute="_compute_budget_totals", store=True, currency_field="currency_id")
    consumed_budget = fields.Monetary(compute="_compute_budget_totals", store=True, currency_field="currency_id")
    available_budget = fields.Monetary(compute="_compute_budget_totals", store=True, currency_field="currency_id")
    recruitment_ids = fields.One2many("hr.recruitment.external", "mpp_position_line_id", string="Recruitment Records")
    applicant_ids = fields.One2many("hr.applicant", "mpp_position_line_id", string="Applicants")
    employee_ids = fields.One2many("hr.employee", "mpp_position_line_id", string="Employees")
    note = fields.Text()

    @api.depends("job_id", "department_id")
    def _compute_name(self):
        for rec in self:
            parts = [rec.job_id.display_name, rec.department_id.display_name]
            rec.name = " / ".join(part for part in parts if part)

    @api.depends(
        "requested_qty",
        "budget_per_head",
        "duration_months",
        "recruitment_ids.mpp_budget_state",
        "recruitment_ids.mpp_reserved_amount",
        "recruitment_ids.odoo_employee_id",
        "applicant_ids.mpp_budget_state",
        "applicant_ids.mpp_reserved_amount",
        "applicant_ids.recruitment_external_id",
        "applicant_ids.recruitment_external_id.odoo_employee_id",
        "employee_ids.mpp_is_active",
        "employee_ids.mpp_salary_budget",
        "employee_ids.mpp_budget_per_head",
    )
    def _compute_budget_totals(self):
        for rec in self:
            active_employees = rec.employee_ids.filtered(lambda e: e.mpp_is_active)
            active_employee_ids = set(active_employees.ids)
            recruitment_reserved = sum(
                rec.recruitment_ids.filtered(lambda r: r.mpp_budget_state == "reserved").mapped("mpp_reserved_amount")
            )
            recruitment_consumed = sum(
                rec.recruitment_ids.filtered(
                    lambda r: r.mpp_budget_state == "consumed"
                    and (not r.odoo_employee_id or r.odoo_employee_id.id not in active_employee_ids)
                ).mapped("mpp_reserved_amount")
            )
            applicant_reserved = sum(
                rec.applicant_ids.filtered(lambda a: a.mpp_budget_state == "reserved").mapped("mpp_reserved_amount")
            )
            applicant_consumed = sum(
                rec.applicant_ids.filtered(
                    lambda a: a.mpp_budget_state == "consumed"
                    and (
                        not a.recruitment_external_id
                        or not a.recruitment_external_id.odoo_employee_id
                        or a.recruitment_external_id.odoo_employee_id.id not in active_employee_ids
                    )
                ).mapped("mpp_reserved_amount")
            )
            employee_consumed = sum(
                rec._get_budget_commitment_amount(
                    emp.mpp_salary_budget or emp.mpp_budget_per_head or rec.budget_per_head
                )
                for emp in active_employees
                if (emp.mpp_salary_budget or emp.mpp_budget_per_head or rec.budget_per_head)
            )
            reserved = recruitment_reserved + applicant_reserved
            consumed = recruitment_consumed + applicant_consumed + employee_consumed
            rec.monthly_budget = rec.requested_qty * rec.budget_per_head
            rec.total_budget = rec.monthly_budget * rec.duration_months
            rec.reserved_budget = reserved
            rec.consumed_budget = consumed
            rec.available_budget = rec.total_budget - reserved - consumed

    @api.depends(
        "requested_qty",
        "employee_ids",
        "employee_ids.mpp_is_active",
        "employee_ids.mpp_budget_source",
        "employee_ids.create_date",
        "line_sla_days",
        "recruitment_start_date",
        "replacement_sla_days",
        "replacement_start_date",
        "recruitment_ids.mpp_budget_state",
        "recruitment_ids.applicant_id",
        "applicant_ids.mpp_budget_state",
    )
    def _compute_recruitment_metrics(self):
        today = fields.Date.context_today(self)
        for rec in self:
            reserved_applicants = rec.applicant_ids.filtered(lambda a: a.mpp_budget_state == "reserved")
            reserved_applicant_ids = set(reserved_applicants.ids)
            reserved_records = rec.recruitment_ids.filtered(
                lambda r: r.mpp_budget_state == "reserved" and (not r.applicant_id or r.applicant_id.id not in reserved_applicant_ids)
            )

            active_employees = rec.employee_ids.filtered(lambda e: e.mpp_is_active)
            reconciled_employees = active_employees.filtered(lambda e: e.mpp_budget_source == "reconciliation")
            hired_from_employee = len(active_employees)
            if hired_from_employee:
                hired_qty = hired_from_employee
            else:
                consumed_applicants = rec.applicant_ids.filtered(lambda a: a.mpp_budget_state == "consumed")
                consumed_applicant_ids = set(consumed_applicants.ids)
                consumed_records = rec.recruitment_ids.filtered(
                    lambda r: r.mpp_budget_state == "consumed" and (not r.applicant_id or r.applicant_id.id not in consumed_applicant_ids)
                )
                hired_qty = len(consumed_applicants) + len(consumed_records)

            pipeline_reserved_qty = len(reserved_applicants) + len(reserved_records)
            reserved_qty = pipeline_reserved_qty + len(reconciled_employees)
            # Reconciliation employees are already active hires, so they must not be counted
            # a second time when deciding whether the line is fulfilled.
            fulfilled_qty = min(hired_qty + pipeline_reserved_qty, rec.requested_qty)
            searching_qty = max(rec.requested_qty - fulfilled_qty, 0)

            if rec.recruitment_start_date and rec.line_sla_days > 0:
                rec.line_sla_deadline = rec.recruitment_start_date + timedelta(days=rec.line_sla_days)
            else:
                rec.line_sla_deadline = False

            if rec.requested_qty and hired_qty >= rec.requested_qty:
                employee_dates = [
                    fields.Date.to_date(emp.create_date)
                    for emp in active_employees
                    if emp.create_date
                ]
                rec.line_filled_date = max(employee_dates) if employee_dates else fields.Date.context_today(rec)
            else:
                rec.line_filled_date = False

            if rec.replacement_start_date and rec.replacement_sla_days > 0:
                rec.replacement_sla_deadline = rec.replacement_start_date + timedelta(days=rec.replacement_sla_days)
            else:
                rec.replacement_sla_deadline = False

            rec.reserved_qty = reserved_qty
            rec.hired_qty = hired_qty
            rec.fulfilled_qty = fulfilled_qty
            rec.searching_qty = searching_qty
            if rec.requested_qty and hired_qty >= rec.requested_qty:
                rec.fulfillment_state = "fulfilled"
            elif hired_qty or reserved_qty:
                rec.fulfillment_state = "in_progress"
            else:
                rec.fulfillment_state = "not_started"
            rec.need_hiring_status = "need_hiring" if searching_qty > 0 else "fulfilled"

            if not rec.replacement_start_date:
                rec.replacement_filled_date = False
                rec.replacement_sla_status = "not_started"
                rec.replacement_sla_days_remaining = rec.replacement_sla_days or 0
                rec.replacement_sla_overdue_days = 0
            else:
                replacement_filled = bool(rec.replacement_start_date and rec.requested_qty and hired_qty >= rec.requested_qty)
                rec.replacement_filled_date = rec.line_filled_date if replacement_filled else False
                replacement_end = rec.replacement_filled_date or today
                replacement_days_used = max((replacement_end - rec.replacement_start_date).days, 0)
                replacement_days_remaining = (rec.replacement_sla_days or 0) - replacement_days_used
                replacement_overdue = abs(replacement_days_remaining) if replacement_days_remaining < 0 else 0
                rec.replacement_sla_days_remaining = max(replacement_days_remaining, 0)
                rec.replacement_sla_overdue_days = replacement_overdue
                if rec.replacement_filled_date:
                    rec.replacement_sla_status = "fulfilled"
                elif replacement_overdue:
                    rec.replacement_sla_status = "overdue"
                elif rec.replacement_sla_days and replacement_days_remaining <= max(int(rec.replacement_sla_days * 0.2), 3):
                    rec.replacement_sla_status = "warning"
                else:
                    rec.replacement_sla_status = "on_track"

    @api.constrains("requested_qty", "budget_per_head")
    def _check_values(self):
        for rec in self:
            if rec.requested_qty <= 0:
                raise ValidationError(_("Requested quantity must be greater than zero."))
            if rec.budget_per_head < 0:
                raise ValidationError(_("Budget per head cannot be negative."))

    def _get_budget_commitment_amount(self, monthly_amount):
        self.ensure_one()
        duration = self.duration_months or self.project_id.mpp_duration_months or 1
        return max(monthly_amount or 0.0, 0.0) * duration

    def _check_budget_available(self, amount):
        self.ensure_one()
        if amount <= 0:
            raise UserError(_("The reservation amount must be greater than zero."))
        if self.project_id.mpp_available_budget < amount:
            raise UserError(self.project_id._get_overbudget_message(amount, line=self))
        if self.available_budget < amount:
            raise UserError(
                _(
                    "This candidate exceeds the approved budget for %(position)s.\n"
                    "Available: %(available).2f\n"
                    "Requested: %(requested).2f"
                )
                % {
                    "position": self.job_id.display_name,
                    "available": self.available_budget,
                    "requested": amount,
                }
            )
        if self.fulfilled_qty >= self.requested_qty:
            raise UserError(_("Approved headcount for this position has been fully used."))

    @api.onchange("project_id")
    def _onchange_project_id(self):
        for rec in self:
            if rec.project_id:
                rec.line_sla_days = rec.project_id.mpp_sla_days

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("project_id"):
                project = self.env["project.master"].browse(vals["project_id"])
                vals["line_sla_days"] = project.mpp_sla_days
                if project.mpp_recruitment_start_date:
                    vals.setdefault("recruitment_start_date", project.mpp_recruitment_start_date)
        records = super().create(vals_list)
        records.with_context(skip_line_sla_sync=True)._sync_sla_from_project()
        return records

    def write(self, vals):
        vals = dict(vals)
        if vals.get("project_id"):
            project = self.env["project.master"].browse(vals["project_id"])
            vals["line_sla_days"] = project.mpp_sla_days
            if project.mpp_recruitment_start_date and not vals.get("recruitment_start_date"):
                vals.setdefault("recruitment_start_date", project.mpp_recruitment_start_date)
        result = super().write(vals)
        if not self.env.context.get("skip_line_sla_sync"):
            self.with_context(skip_line_sla_sync=True)._sync_sla_from_project()
        return result

    def unlink(self):
        return super().unlink()

    def _sync_sla_from_project(self):
        for rec in self:
            vals = {}
            if not rec.recruitment_start_date and rec.project_id.mpp_recruitment_start_date:
                vals["recruitment_start_date"] = rec.project_id.mpp_recruitment_start_date
            if rec.line_sla_days != rec.project_id.mpp_sla_days:
                vals["line_sla_days"] = rec.project_id.mpp_sla_days
            if vals:
                rec.with_context(skip_line_sla_sync=True).write(vals)

    def action_start_replacement_sla(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.write({
                "replacement_start_date": today,
                "replacement_sla_days": rec.line_sla_days,
            })

    def action_post_to_job_portal(self):
        posted_count = 0
        unsupported_count = 0
        for rec in self:
            if rec.searching_qty <= 0:
                raise UserError(_("This position line is already fulfilled and no longer needs hiring."))
            rec.action_create_or_update_job_post()
            job = rec.job_post_id
            if not job:
                continue
            if "website_published" in job._fields:
                job.website_published = True
                posted_count += 1
            elif "is_published" in job._fields:
                job.is_published = True
                posted_count += 1
            else:
                unsupported_count += 1

        if posted_count == 0 and unsupported_count:
            raise UserError(
                _(
                    "Job portal publish fields are not available on Position master data.\n"
                    "Please install/enable the recruitment website portal feature."
                )
            )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Job Portal"),
                "message": _("%(posted)s position line(s) posted to job portal.") % {"posted": posted_count},
                "type": "success" if posted_count else "warning",
                "sticky": False,
            },
        }

    def _prepare_hr_job_vals(self):
        self.ensure_one()
        project_label = self.project_id.project_code or self.project_id.project_name or _("Project")
        job_name = "%s - %s" % (self.job_id.name, project_label)
        recruiter_user = self.recruiter_id.user_id
        description_parts = [
            _("MPP Project: %s") % (self.project_id.project_name or "-"),
            _("Project Code: %s") % (self.project_id.project_code or "-"),
        ]
        if self.note:
            description_parts.append(_("Requirement Notes: %s") % self.note)
        return {
            "name": job_name,
            "department_id": self.department_id.id,
            "company_id": self.project_id.mpp_requester_id.company_id.id or self.env.company.id,
            "user_id": recruiter_user.id if recruiter_user else False,
            "no_of_recruitment": self.requested_qty,
            "mpp_position_line_id": self.id,
            "description": "<br/>".join(description_parts),
        }

    def action_create_or_update_job_post(self):
        HrJob = self.env["hr.job"]
        for rec in self:
            vals = rec._prepare_hr_job_vals()
            if rec.job_post_id:
                rec.job_post_id.write(vals)
            else:
                rec.job_post_id = HrJob.create(vals)
