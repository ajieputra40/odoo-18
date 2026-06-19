# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import UserError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    _MPP_BUDGET_GROUPS = (
        "mpp_project_budget.group_mpp_user,"
        "base.group_system,"
        "mpp_project_budget.group_mpp_hr_manager,"
        "hr_wf_kontrak.group_ir"
    )

    mpp_project_id = fields.Many2one(
        "project.master",
        string="MPP Project",
        copy=False,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_position_line_id = fields.Many2one(
        "project.master.position.line",
        string="MPP Position Line",
        copy=False,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_currency_id = fields.Many2one(
        related="mpp_project_id.mpp_currency_id",
        string="MPP Currency",
        readonly=True,
        store=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_budget_per_head = fields.Monetary(
        string="MPP Budget per Head / Month",
        currency_field="mpp_currency_id",
        copy=False,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_salary_budget = fields.Monetary(
        string="MPP Salary / Cost",
        currency_field="mpp_currency_id",
        copy=False,
        help="Approved monthly employee cost from MPP used for downstream project budget handling.",
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_budget_source = fields.Selection(
        [
            ("applicant", "Applicant"),
            ("recruitment", "Recruitment Form"),
            ("reconciliation", "Employee Reconciliation"),
        ],
        string="MPP Budget Source",
        copy=False,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_is_active = fields.Boolean(
        string="Active on MPP",
        default=True,
        copy=False,
        groups=_MPP_BUDGET_GROUPS,
        help="Used to determine whether the employee still occupies the approved MPP position.",
    )
    mpp_exit_clearance_id = fields.Many2one(
        "hr.workflow.exit.clearance",
        string="MPP Exit Clearance",
        copy=False,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_project_code = fields.Char(
        related="mpp_project_id.project_code",
        string="Project Code",
        store=True,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_project_name = fields.Char(
        related="mpp_project_id.project_name",
        string="Project Name",
        store=True,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_project_total_budget = fields.Monetary(
        related="mpp_project_id.mpp_total_budget",
        string="Project Total Budget",
        currency_field="mpp_currency_id",
        store=True,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_project_consumed_budget = fields.Monetary(
        related="mpp_project_id.mpp_consumed_budget",
        string="Project Consumed Budget",
        currency_field="mpp_currency_id",
        store=True,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )
    mpp_project_available_budget = fields.Monetary(
        related="mpp_project_id.mpp_available_budget",
        string="Project Available Budget",
        currency_field="mpp_currency_id",
        store=True,
        readonly=True,
        groups=_MPP_BUDGET_GROUPS,
    )

    def _sync_mpp_budget_values_from_link(self):
        updated_count = 0
        for employee in self.sudo():
            line = employee.mpp_position_line_id
            if not line:
                continue
            vals = {}
            if employee.mpp_project_id != line.project_id:
                vals["mpp_project_id"] = line.project_id.id
            if employee.mpp_budget_per_head != line.budget_per_head:
                vals["mpp_budget_per_head"] = line.budget_per_head
            if not employee.mpp_salary_budget:
                vals["mpp_salary_budget"] = line.budget_per_head
            if not employee.mpp_budget_source:
                vals["mpp_budget_source"] = "recruitment"
            if vals:
                employee.write(vals)
                updated_count += 1
        return updated_count

    def _get_mpp_transfer_amount(self):
        self.ensure_one()
        return self.mpp_salary_budget or self.mpp_budget_per_head or 0.0

    def _find_mpp_target_project(self, project_code):
        self.ensure_one()
        project_code = (project_code or "").strip()
        if not project_code:
            raise UserError(_("Project Code is required for MPP transfer."))
        projects = self.env["project.master"].sudo().search([("project_code", "=", project_code)])
        projects = projects.filtered(lambda p: bool(p.mpp_line_ids))
        if not projects:
            raise UserError(_("MPP project with code '%s' was not found.") % project_code)
        if len(projects) > 1:
            raise UserError(_("Multiple MPP projects found with code '%s'. Please keep project code unique.") % project_code)
        return projects[0]

    def _find_mpp_target_line(self, project, target_job=False, target_dept=False):
        self.ensure_one()
        lines = project.mpp_line_ids
        if not lines:
            raise UserError(_("MPP project '%s' has no manpower lines.") % (project.project_code or project.project_name or "-"))

        def _with_need_hiring(recordset):
            needed = recordset.filtered(lambda l: l.searching_qty > 0)
            return needed or recordset

        scoped = lines
        if target_job:
            scoped = scoped.filtered(lambda l: l.job_id == target_job)
        if target_dept:
            scoped = scoped.filtered(lambda l: l.department_id == target_dept)
        scoped = _with_need_hiring(scoped)

        if not scoped and target_job:
            scoped = _with_need_hiring(lines.filtered(lambda l: l.job_id == target_job))
        if not scoped and target_dept:
            scoped = _with_need_hiring(lines.filtered(lambda l: l.department_id == target_dept))
        if not scoped:
            scoped = _with_need_hiring(lines)

        if not scoped:
            raise UserError(_("No target MPP position line found for project '%s'.") % (project.project_code or project.project_name or "-"))

        return scoped.sorted(lambda l: (l.searching_qty <= 0, l.sequence, l.id))[0]

    def _get_or_create_mpp_target_line(self, project, target_job=False, target_dept=False, old_line=False, amount=0.0):
        self.ensure_one()
        lines = project.mpp_line_ids

        exact = lines.filtered(lambda l: l.job_id == target_job and l.department_id == target_dept) if target_job and target_dept else self.env["project.master.position.line"]
        if exact:
            target_line = exact.sorted(lambda l: (l.searching_qty <= 0, l.sequence, l.id))[0]
            active_count = self.env["hr.employee"].sudo().search_count([
                ("mpp_position_line_id", "=", target_line.id),
                ("mpp_is_active", "=", True),
            ])
            if active_count >= target_line.requested_qty:
                target_line.write({"requested_qty": target_line.requested_qty + 1})
            return target_line

        if not target_job or not target_dept:
            return self._find_mpp_target_line(project, target_job=target_job, target_dept=target_dept)

        budget_per_head = 0.0
        if old_line and old_line.budget_per_head:
            budget_per_head = old_line.budget_per_head
        elif self.mpp_budget_per_head:
            budget_per_head = self.mpp_budget_per_head
        elif amount:
            budget_per_head = amount

        new_line_vals = {
            "project_id": project.id,
            "department_id": target_dept.id,
            "job_id": target_job.id,
            "designation_id": old_line.designation_id.id if old_line and old_line.designation_id else False,
            "recruiter_id": old_line.recruiter_id.id if old_line and old_line.recruiter_id else False,
            "employment_type": old_line.employment_type if old_line and old_line.employment_type else "contract",
            "requested_qty": 1,
            "budget_per_head": budget_per_head,
            "note": _("Auto-created from MPD transfer for employee: %s") % self.name,
        }
        return self.env["project.master.position.line"].sudo().create(new_line_vals)

    def _validate_mpp_transfer_budget(self, old_project, old_line, new_project, new_line, amount):
        self.ensure_one()
        if not amount:
            return
        same_project = old_project and old_project == new_project
        effective_project_available = (new_project.mpp_available_budget or 0.0) + (amount if same_project else 0.0)

        if effective_project_available < amount:
            raise UserError(
                _(
                    "Employee move exceeds target project budget.\n"
                    "Employee: %(employee)s\n"
                    "Target Project: %(project)s\n"
                    "Required Cost: %(required).2f\n"
                    "Available Budget: %(available).2f"
                )
                % {
                    "employee": self.name,
                    "project": new_project.project_code or new_project.project_name or "-",
                    "required": amount,
                    "available": effective_project_available,
                }
            )

        effective_line_available = (new_line.available_budget or 0.0) + (amount if old_line and old_line == new_line else 0.0)
        if old_line != new_line and effective_line_available < amount:
            raise UserError(
                _(
                    "Employee move exceeds target line budget.\n"
                    "Employee: %(employee)s\n"
                    "Target Line: %(line)s\n"
                    "Required Cost: %(required).2f\n"
                    "Line Available: %(available).2f"
                )
                % {
                    "employee": self.name,
                    "line": new_line.display_name,
                    "required": amount,
                    "available": effective_line_available,
                }
            )

    def _move_mpp_recruitment_budget(self, old_project, old_line, new_project, new_line, amount):
        self.ensure_one()
        Recruitment = self.env["hr.recruitment.external"].sudo()
        domain = [
            ("odoo_employee_id", "=", self.id),
            ("mpp_budget_state", "in", ("reserved", "consumed")),
        ]
        if old_line:
            domain.append(("mpp_position_line_id", "=", old_line.id))
        recruitment = Recruitment.search(domain, order="id desc", limit=1)
        if not recruitment:
            return False
        recruitment_vals = {
            "mpp_project_id": new_project.id,
            "mpp_position_line_id": new_line.id,
        }
        if amount:
            recruitment_vals["mpp_reserved_amount"] = amount
        if recruitment.mpp_budget_state != "consumed":
            recruitment_vals["mpp_budget_state"] = "consumed"
        recruitment.write(recruitment_vals)
        return True

    def action_transfer_mpp_on_mpd(self, project_code, target_job=False, target_dept=False, validate_only=False):
        for employee in self.sudo():
            old_project = employee.mpp_project_id
            old_line = employee.mpp_position_line_id

            new_project = employee._find_mpp_target_project(project_code)
            amount = employee._get_mpp_transfer_amount()
            new_line = employee._get_or_create_mpp_target_line(
                new_project,
                target_job=target_job,
                target_dept=target_dept,
                old_line=old_line,
                amount=amount,
            )
            if old_project == new_project and old_line == new_line:
                continue
            employee._validate_mpp_transfer_budget(old_project, old_line, new_project, new_line, amount)

            if validate_only:
                continue

            moved_budget = employee._move_mpp_recruitment_budget(old_project, old_line, new_project, new_line, amount)
            employee.write({
                "mpp_project_id": new_project.id,
                "mpp_position_line_id": new_line.id,
                "mpp_budget_per_head": new_line.budget_per_head,
                "mpp_is_active": True,
                "mpp_exit_clearance_id": False,
            })

            if old_line:
                old_line.action_start_replacement_sla()
                active_count = self.env["hr.employee"].sudo().search_count([
                    ("mpp_position_line_id", "=", old_line.id),
                    ("mpp_is_active", "=", True),
                ])
                rehire_needed = active_count < old_line.requested_qty
                if rehire_needed and old_project and old_project.mpp_state in ("approved", "in_recruitment", "closed"):
                    old_project.write({"mpp_state": "submitted"})

            if not moved_budget and amount:
                local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
                employee.message_post(
                    body=_(
                        "<b>Date Time:</b> %s<br/>"
                        "MPP move completed, but no recruitment budget record was found to transfer.\n"
                        "Budget dashboards may need manual adjustment."
                    ) % local_dt
                )

    def action_release_mpp_budget_on_exit(self, clearance=False):
        Recruitment = self.env["hr.recruitment.external"].sudo()
        for employee in self.sudo():
            if not employee.mpp_project_id or not employee.mpp_position_line_id or not employee.mpp_is_active:
                continue

            recruitment = Recruitment.search([
                ("odoo_employee_id", "=", employee.id),
                ("mpp_project_id", "=", employee.mpp_project_id.id),
                ("mpp_position_line_id", "=", employee.mpp_position_line_id.id),
            ], order="id desc", limit=1)

            if recruitment and recruitment.mpp_budget_state in ("reserved", "consumed"):
                recruitment.write({
                    "mpp_budget_state": "released",
                    "mpp_reserved_amount": 0.0,
                })

            employee.write({
                "mpp_is_active": False,
                "mpp_exit_clearance_id": clearance.id if clearance else False,
            })

            position_line = employee.mpp_position_line_id
            position_line.action_start_replacement_sla()

            active_count = self.env["hr.employee"].sudo().search_count([
                ("mpp_position_line_id", "=", position_line.id),
                ("mpp_is_active", "=", True),
            ])
            rehire_needed = active_count < position_line.requested_qty
            if rehire_needed and employee.mpp_project_id.mpp_state in ("approved", "in_recruitment", "closed"):
                employee.mpp_project_id.write({"mpp_state": "submitted"})

        return True
