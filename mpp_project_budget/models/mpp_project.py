# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta


class ProjectMaster(models.Model):
    _name = "project.master"
    _inherit = ["project.master", "mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"
    _MPP_NOTIFY_FIELDS = {"mpp_state"}

    @api.model
    def get_menu_badges(self):
        counts = {}
        if self.env.user.has_group("mpp_project_budget.group_mpp_user"):
            counts["mpp_project_budget.menu_mpp_root"] = self.search_count([("mpp_state", "=", "draft")])
        return counts

    def _ensure_mpp_role_access(self, state_role):
        role_map = {
            "draft": "mpp_project_budget.group_mpp_pmo_requester",
            "submitted": "mpp_project_budget.group_mpp_pmo",
            "approved": "mpp_project_budget.group_mpp_hr_manager",
        }
        message_map = {
            "draft": _("Only PMO Requester can process MPP records in Draft state."),
            "submitted": _("Only PMO Approver can process MPP records in Submitted state."),
            "approved": _("Only HR Manager can process MPP records in Approved/In Recruitment state."),
        }
        group_xmlid = role_map.get(state_role)
        if group_xmlid and not self.env.user.has_group(group_xmlid):
            raise UserError(message_map[state_role])

    def _get_mpp_notification_recipients(self):
        users = (
            self.env.ref("mpp_project_budget.group_mpp_user").users
            | self.env.ref("mpp_project_budget.group_mpp_hr_manager").users
        )
        recipients = []
        for user in users:
            email = user.email or user.partner_id.email
            if email:
                recipients.append(email)
        return sorted(set(recipients))

    def _get_mpp_record_url(self):
        self.ensure_one()
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        return "%s/web#id=%s&model=project.master&view_type=form" % (base_url, self.id)

    def _format_mpp_field_value(self, field_name, value):
        field = self._fields.get(field_name)
        if not field:
            return value or "-"
        if field.type == "many2one":
            if not value:
                return "-"
            if isinstance(value, models.BaseModel):
                return value.display_name
            return self.env[field.comodel_name].browse(value).display_name
        if field.type == "selection":
            selection = dict(field.selection)
            return selection.get(value, value or "-")
        if field.type == "boolean":
            return _("Yes") if value else _("No")
        if field.type == "date":
            return fields.Date.to_string(value) if value else "-"
        if field.type == "datetime":
            return fields.Datetime.to_string(value) if value else "-"
        if field.type == "many2many":
            return _("Updated")
        return value if value not in (False, None, "") else "-"

    def _notify_mpp_change(self, title, change_lines):
        self.ensure_one()
        recipients = self._get_mpp_notification_recipients()
        if not recipients or not change_lines:
            return
        project_label = self.project_name or self.project_code or _("MPP Project")
        record_url = self._get_mpp_record_url()
        body_lines = "".join("<li>%s</li>" % line for line in change_lines)
        mail_values = {
            "subject": "%s - %s" % (project_label, title),
            "body_html": """
                Halo,<br/><br/>
                Terdapat perubahan pada MPP berikut:<br/>
                <strong>%s</strong><br/>
                <strong>Project Code:</strong> %s<br/>
                <strong>Status:</strong> %s<br/><br/>
                <strong>Detail perubahan:</strong>
                <ul>%s</ul>
                Silakan buka MPP melalui tautan berikut:<br/>
                <a href="%s">%s</a><br/><br/>
                Salam,<br/>
                Sistem MPP Odoo
            """ % (
                project_label,
                self.project_code or "-",
                self._format_mpp_field_value("mpp_state", self.mpp_state),
                body_lines,
                record_url,
                record_url,
            ),
            "email_to": ",".join(recipients),
            "email_from": "no-reply@pmt.co.id",
            "auto_delete": True,
        }
        self.env["mail.mail"].sudo().create(mail_values).send()

    def _build_mpp_change_lines(self, old_values, vals):
        change_lines = []
        for field_name in sorted(set(vals) & self._MPP_NOTIFY_FIELDS):
            old_value = old_values.get(field_name)
            new_value = self[field_name]
            old_display = self._format_mpp_field_value(field_name, old_value)
            new_display = self._format_mpp_field_value(field_name, new_value)
            if old_display != new_display:
                change_lines.append("%s: %s -> %s" % (self._fields[field_name].string, old_display, new_display))
        return change_lines

    def _get_requester_department(self, user):
        if not user:
            return False
        employee = self.env["hr.employee"].search([("user_id", "=", user.id)], limit=1)
        return employee.department_id if employee else False

    mpp_requester_id = fields.Many2one(
        "res.users",
        string="PMO Requester",
        default=lambda self: self.env.user if self.env.user.has_group("mpp_project_budget.group_mpp_pmo_requester") else False,
        domain=lambda self: [("groups_id", "in", self.env.ref("mpp_project_budget.group_mpp_pmo_requester").id)],
        tracking=True,
    )
    mpp_project_code_id = fields.Many2one(
        "project.master",
        string="Project Code",
        tracking=True,
        help="Select an existing project master to reuse its project code and project name.",
    )
    mpp_company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        tracking=True,
    )
    mpp_business_unit_id = fields.Many2one(
        "mpp.business.unit",
        string="Business Unit",
        domain="[('blocked', '=', False)]",
        tracking=True,
    )
    mpp_customer_id = fields.Many2one(
        "mpp.customer",
        string="Customer",
        domain="[('blocked', '=', False)]",
        tracking=True,
    )
    mpp_region_id = fields.Many2one(
        "mpp.region",
        string="Region",
        domain="[('blocked', '=', False)]",
        tracking=True,
    )
    mpp_department_id = fields.Many2one("hr.department", string="Department", tracking=True)
    mpp_manager_id = fields.Many2one("hr.employee", string="Project Manager", tracking=True)
    mpp_date_start = fields.Date(string="MPP Start Date", tracking=True, required=True)
    mpp_date_end = fields.Date(string="MPP End Date", tracking=True, required=True)
    mpp_currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id.id,
    )
    mpp_note = fields.Text(string="MPP Notes", tracking=True)
    mpp_budget_attachment_ids = fields.Many2many(
        "ir.attachment",
        "project_master_mpp_budget_attachment_rel",
        "project_id",
        "attachment_id",
        string="Budget Attachments",
        help="Attach supporting budget files (PDF, image, CSV, Excel, etc.).",
        copy=False,
    )
    mpp_sla_days = fields.Integer(
        string="Recruitment SLA (Days)",
        default=0,
        tracking=True,
        help="Target number of days for HR to fulfill this MPP project after recruitment starts.",
    )
    mpp_recruitment_start_date = fields.Date(
        string="Recruitment Start Date",
        tracking=True,
        copy=False,
    )
    mpp_sla_deadline = fields.Date(
        string="SLA Deadline",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_filled_date = fields.Date(
        string="Filled Date",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_sla_status = fields.Selection(
        [
            ("not_started", "Not Started"),
            ("on_track", "On Track"),
            ("warning", "Near SLA"),
            ("overdue", "Over SLA"),
            ("fulfilled", "Fulfilled"),
        ],
        string="SLA Status",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_sla_days_used = fields.Integer(
        string="SLA Days Used",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_sla_days_remaining = fields.Integer(
        string="SLA Days Remaining",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_sla_overdue_days = fields.Integer(
        string="Overdue Days",
        compute="_compute_mpp_sla_metrics",
        store=True,
    )
    mpp_state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("in_recruitment", "In Recruitment"),
            ("closed", "Closed"),
            ("cancel", "Cancelled"),
        ],
        string="MPP Status",
        default="draft",
        tracking=True,
    )
    mpp_line_ids = fields.One2many(
        "project.master.position.line",
        "project_id",
        string="Manpower Lines",
    )
    mpp_employee_ids = fields.One2many(
        "hr.employee",
        "mpp_project_id",
        string="MPP Employees",
    )
    mpp_total_budget_old = fields.Monetary(
        string="Old Total Project Budget",
        currency_field="mpp_currency_id",
        tracking=True,
    )
    mpp_total_budget = fields.Monetary(
        string="Total Project Budget",
        currency_field="mpp_currency_id",
        tracking=True,
    )
    mpp_line_budget_total = fields.Monetary(
        compute="_compute_mpp_budget_metrics",
        store=True,
        currency_field="mpp_currency_id",
    )
    mpp_reserved_budget = fields.Monetary(compute="_compute_mpp_budget_metrics", store=True, currency_field="mpp_currency_id")
    mpp_consumed_budget = fields.Monetary(
        compute="_compute_mpp_budget_metrics",
        store=True,
        currency_field="mpp_currency_id",
    )
    mpp_available_budget = fields.Monetary(
        compute="_compute_mpp_budget_metrics",
        store=True,
        currency_field="mpp_currency_id",
    )
    mpp_over_budget_amount = fields.Monetary(
        compute="_compute_mpp_budget_metrics",
        store=True,
        currency_field="mpp_currency_id",
    )
    mpp_budget_usage_pct = fields.Float(compute="_compute_mpp_budget_metrics", store=True)
    mpp_budget_usage_bar_pct = fields.Float(compute="_compute_mpp_budget_metrics", store=True)
    mpp_budget_health = fields.Selection(
        [
            ("healthy", "Healthy"),
            ("warning", "Low Budget"),
            ("over", "Over Budget"),
        ],
        compute="_compute_mpp_budget_metrics",
        store=True,
    )
    mpp_requested_headcount = fields.Integer(compute="_compute_mpp_budget_metrics", store=True)
    mpp_hired_headcount = fields.Integer(compute="_compute_mpp_budget_metrics", store=True)
    mpp_duration_months = fields.Integer(compute="_compute_mpp_duration_months", store=True, string="Duration (Months)")
    mpp_overbudget_request_ids = fields.One2many("mpp.overbudget.request", "project_id", string="Over Budget Requests")

    def _get_employee_actual_monthly_budget(self):
        self.ensure_one()
        total = 0.0
        for employee in self.mpp_employee_ids.filtered(lambda emp: emp.mpp_is_active):
            total += (
                employee.mpp_salary_budget
                or employee.mpp_budget_per_head
                or employee.mpp_position_line_id.budget_per_head
                or 0.0
            )
        return total

    @api.onchange("mpp_project_code_id")
    def _onchange_mpp_project_code_id(self):
        for rec in self:
            if rec.mpp_project_code_id:
                rec.project_code = rec.mpp_project_code_id.project_code
                rec.project_name = rec.mpp_project_code_id.project_name

    @api.onchange("mpp_requester_id")
    def _onchange_mpp_requester_id(self):
        for rec in self:
            department = rec._get_requester_department(rec.mpp_requester_id)
            if department:
                rec.mpp_department_id = department

    @staticmethod
    def _sla_days_from_start(start_date, today):
        return (start_date - today).days if start_date and today else 0

    @api.onchange("mpp_date_start")
    def _onchange_mpp_date_start(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.mpp_date_start and not rec.mpp_sla_days:
                rec.mpp_sla_days = rec._sla_days_from_start(rec.mpp_date_start, today)

    @api.model_create_multi
    def create(self, vals_list):
        today = fields.Date.context_today(self)
        for vals in vals_list:
            project_code_id = vals.get("mpp_project_code_id")
            if project_code_id:
                project = self.env["project.master"].browse(project_code_id)
                vals.setdefault("project_code", project.project_code)
                vals.setdefault("project_name", project.project_name)
            requester_id = vals.get("mpp_requester_id")
            if requester_id and not vals.get("mpp_department_id"):
                department = self._get_requester_department(self.env["res.users"].browse(requester_id))
                if department:
                    vals["mpp_department_id"] = department.id
            if "mpp_sla_days" not in vals and vals.get("mpp_date_start"):
                start_date = fields.Date.to_date(vals["mpp_date_start"])
                vals["mpp_sla_days"] = self._sla_days_from_start(start_date, today)
        return super().create(vals_list)

    def write(self, vals):
        sync_line_sla = "mpp_sla_days" in vals
        old_values_map = {}
        notify_fields = set(vals) & self._MPP_NOTIFY_FIELDS
        if notify_fields:
            for rec in self:
                old_values_map[rec.id] = {
                    field_name: rec[field_name]
                    for field_name in notify_fields
                }
        if vals.get("mpp_project_code_id"):
            project_code = self.env["project.master"].browse(vals["mpp_project_code_id"])
            vals = dict(vals)
            vals.setdefault("project_code", project_code.project_code)
            vals.setdefault("project_name", project_code.project_name)
        if vals.get("mpp_requester_id") and not vals.get("mpp_department_id"):
            vals = dict(vals)
            department = self._get_requester_department(self.env["res.users"].browse(vals["mpp_requester_id"]))
            if department:
                vals["mpp_department_id"] = department.id
        result = super().write(vals)
        if sync_line_sla:
            for rec in self:
                if rec.mpp_line_ids:
                    rec.mpp_line_ids.with_context(skip_line_sla_sync=True).write({"line_sla_days": rec.mpp_sla_days})
        if notify_fields:
            for rec in self:
                change_lines = rec._build_mpp_change_lines(old_values_map.get(rec.id, {}), vals)
                if change_lines:
                    rec._notify_mpp_change(_("MPP Updated"), change_lines)
        return result

    @api.depends("mpp_date_start", "mpp_date_end")
    def _compute_mpp_duration_months(self):
        for rec in self:
            if rec.mpp_date_start and rec.mpp_date_end and rec.mpp_date_end >= rec.mpp_date_start:
                delta = relativedelta(rec.mpp_date_end, rec.mpp_date_start)
                months = delta.years * 12 + delta.months
                if delta.days >= 0:
                    months += 1
                rec.mpp_duration_months = max(months, 1)
            else:
                rec.mpp_duration_months = 0

    @api.depends(
        "mpp_sla_days",
        "mpp_recruitment_start_date",
        "mpp_line_ids.hired_qty",
        "mpp_line_ids.requested_qty",
        "mpp_line_ids.line_filled_date",
    )
    def _compute_mpp_sla_metrics(self):
        today = fields.Date.context_today(self)
        for rec in self:
            deadline = False
            if rec.mpp_recruitment_start_date and rec.mpp_sla_days > 0:
                deadline = rec.mpp_recruitment_start_date + timedelta(days=rec.mpp_sla_days)
            rec.mpp_sla_deadline = deadline

            lines_fulfilled = rec.mpp_line_ids and all(line.hired_qty >= line.requested_qty for line in rec.mpp_line_ids)
            if lines_fulfilled:
                line_dates = [line.line_filled_date for line in rec.mpp_line_ids if line.line_filled_date]
                rec.mpp_filled_date = max(line_dates) if line_dates else today
            else:
                rec.mpp_filled_date = False

            if not rec.mpp_recruitment_start_date:
                rec.mpp_sla_status = "not_started"
                rec.mpp_sla_days_used = 0
                rec.mpp_sla_days_remaining = rec.mpp_sla_days
                rec.mpp_sla_overdue_days = 0
                continue

            end_date = rec.mpp_filled_date or today
            days_used = max((end_date - rec.mpp_recruitment_start_date).days, 0)
            days_remaining = rec.mpp_sla_days - days_used
            overdue_days = abs(days_remaining) if days_remaining < 0 else 0

            rec.mpp_sla_days_used = days_used
            rec.mpp_sla_days_remaining = max(days_remaining, 0)
            rec.mpp_sla_overdue_days = overdue_days

            if rec.mpp_filled_date:
                rec.mpp_sla_status = "fulfilled"
            elif overdue_days:
                rec.mpp_sla_status = "overdue"
            elif rec.mpp_sla_days and days_remaining <= max(int(rec.mpp_sla_days * 0.2), 3):
                rec.mpp_sla_status = "warning"
            else:
                rec.mpp_sla_status = "on_track"

    @api.depends(
        "mpp_total_budget",
        "mpp_duration_months",
        "mpp_line_ids.total_budget",
        "mpp_line_ids.reserved_budget",
        "mpp_line_ids.requested_qty",
        "mpp_employee_ids.mpp_is_active",
        "mpp_employee_ids.mpp_salary_budget",
        "mpp_employee_ids.mpp_budget_per_head",
        "mpp_employee_ids.mpp_position_line_id",
        "mpp_employee_ids.mpp_position_line_id.budget_per_head",
    )
    def _compute_mpp_budget_metrics(self):
        for rec in self:
            line_budget_total = sum(rec.mpp_line_ids.mapped("total_budget"))
            reserved_budget = sum(rec.mpp_line_ids.mapped("reserved_budget"))
            actual_monthly_budget = rec._get_employee_actual_monthly_budget()
            consumed_budget = actual_monthly_budget * rec.mpp_duration_months
            rec.mpp_line_budget_total = line_budget_total
            rec.mpp_reserved_budget = reserved_budget
            rec.mpp_consumed_budget = consumed_budget
            rec.mpp_available_budget = rec.mpp_total_budget - reserved_budget - consumed_budget
            rec.mpp_over_budget_amount = abs(rec.mpp_available_budget) if rec.mpp_available_budget < 0 else 0.0
            rec.mpp_budget_usage_pct = ((
                (reserved_budget + consumed_budget) / rec.mpp_total_budget
            ) * 100.0) if rec.mpp_total_budget else 0.0
            rec.mpp_budget_usage_bar_pct = min(max(rec.mpp_budget_usage_pct, 0.0), 100.0)
            if rec.mpp_available_budget < 0:
                rec.mpp_budget_health = "over"
            elif rec.mpp_total_budget and rec.mpp_available_budget <= (rec.mpp_total_budget * 0.2):
                rec.mpp_budget_health = "warning"
            else:
                rec.mpp_budget_health = "healthy"
            rec.mpp_requested_headcount = sum(rec.mpp_line_ids.mapped("requested_qty"))
            rec.mpp_hired_headcount = len(rec.mpp_employee_ids.filtered(lambda emp: emp.mpp_is_active))

    @api.constrains("mpp_date_start", "mpp_date_end")
    def _check_mpp_dates(self):
        for rec in self:
            if rec.mpp_date_start and rec.mpp_date_end and rec.mpp_date_end < rec.mpp_date_start:
                raise ValidationError(_("MPP end date must be greater than or equal to MPP start date."))

    @api.constrains("mpp_total_budget", "mpp_line_ids", "mpp_line_ids.total_budget")
    def _check_project_budget_limit(self):
        for rec in self:
            if rec.mpp_total_budget and rec.mpp_line_budget_total > rec.mpp_total_budget:
                raise ValidationError(
                    _(
                        "Total manpower line budget exceeds the project budget.\n"
                        "Project Budget: %(project).2f\n"
                        "Line Budget Total: %(lines).2f"
                    )
                    % {"project": rec.mpp_total_budget, "lines": rec.mpp_line_budget_total}
                )

    def _get_overbudget_message(self, amount, line=None):
        self.ensure_one()
        project_over = amount - self.mpp_available_budget if self.mpp_available_budget < amount else 0.0
        line_over = 0.0
        if line and line.available_budget < amount:
            line_over = amount - line.available_budget
        parts = [
            _("This applicant would exceed the approved MPP budget."),
            _("Project Available Budget: %.2f") % self.mpp_available_budget,
            _("Requested Applicant Cost: %.2f") % amount,
        ]
        if project_over:
            parts.append(_("Project Over Budget By: %.2f") % project_over)
        if line_over:
            parts.append(_("Position Line Over Budget By: %.2f") % line_over)
        return "\n".join(parts)

    def action_mpp_submit(self):
        self._ensure_mpp_role_access("draft")
        for rec in self:
            if rec.mpp_state != "draft":
                raise UserError(_("Only Draft MPP projects can be submitted."))
            if not rec.mpp_line_ids:
                raise UserError(_("Add at least one manpower line before submitting."))
            if rec.mpp_total_budget <= 0:
                raise UserError(_("Set Total Project Budget before submitting."))
            if rec.mpp_duration_months <= 0:
                raise UserError(_("MPP project duration must be at least one month."))
            rec.mpp_line_ids._sync_sla_from_project()
            rec.mpp_line_ids.action_create_or_update_job_post()
            rec.mpp_state = "submitted"

    def action_mpp_approve(self):
        self._ensure_mpp_role_access("submitted")
        if any(rec.mpp_state != "submitted" for rec in self):
            raise UserError(_("Only Submitted MPP projects can be approved."))
        self.write({"mpp_state": "approved"})

    def action_mpp_start_recruitment(self):
        self._ensure_mpp_role_access("approved")
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.mpp_state != "approved":
                raise UserError(_("Only approved MPP projects can move to recruitment."))
            if not rec.mpp_line_ids:
                raise UserError(_("Add at least one manpower line before starting recruitment."))
            if not rec.mpp_recruitment_start_date:
                rec.mpp_recruitment_start_date = today
            rec.mpp_line_ids._sync_sla_from_project()
            rec.mpp_line_ids.action_create_or_update_job_post()
        self.write({"mpp_state": "in_recruitment"})

    def action_mpp_close(self):
        self._ensure_mpp_role_access("approved")
        self.write({"mpp_state": "closed"})

    def action_mpp_cancel(self):
        for rec in self:
            if rec.mpp_state == "draft":
                rec._ensure_mpp_role_access("draft")
            elif rec.mpp_state == "submitted":
                rec._ensure_mpp_role_access("submitted")
            else:
                rec._ensure_mpp_role_access("approved")
        self.write({"mpp_state": "draft"})

    def action_import_position_plan(self):
        self.ensure_one()
        self._ensure_mpp_role_access("draft")
        if self.mpp_state != "draft":
            raise UserError(_("Position plan import is only allowed while MPP is in Draft state."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Import Position Plan"),
            "res_model": "mpp.position.import.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_project_id": self.id},
        }
