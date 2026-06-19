# -*- coding: utf-8 -*-
import base64
import csv
import io
import re

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MppEmployeeReconciliationWizard(models.TransientModel):
    _name = "mpp.employee.reconciliation.wizard"
    _description = "MPP Employee Reconciliation Wizard"

    only_unlinked = fields.Boolean(string="Only Unlinked Employees", default=True)
    line_ids = fields.One2many(
        "mpp.employee.reconciliation.wizard.line",
        "wizard_id",
        string="Matches",
    )
    total_count = fields.Integer(string="Total Employees", compute="_compute_counts")
    ready_count = fields.Integer(string="Ready to Apply", compute="_compute_counts")
    issue_count = fields.Integer(string="Needs Review", compute="_compute_counts")

    @api.depends("line_ids.status", "line_ids.apply_match")
    def _compute_counts(self):
        for wizard in self:
            wizard.total_count = len(wizard.line_ids)
            wizard.ready_count = len(wizard.line_ids.filtered(lambda l: l.apply_match and l.status in ("matched", "update_link", "already_linked")))
            wizard.issue_count = len(wizard.line_ids.filtered(lambda l: l.status not in ("matched", "update_link", "already_linked")))

    def _get_source_employees(self):
        domain = [
            ("active", "=", True),
            ("x_employee_status_actual", "=", "Active"),
            ("x_project_code", "!=", False),
            ("x_position_job", "!=", False),
        ]
        if self.only_unlinked:
            domain.append(("mpp_project_id", "=", False))
        return self.env["hr.employee"].sudo().search(domain, order="name")

    def _resolve_project(self, employee):
        code = (employee.x_project_code or "").strip()
        projects = self.env["project.master"].sudo().search([("project_code", "=", code)])
        if not projects:
            return False, "project_not_found", _("MPP project code '%s' was not found.") % code
        if len(projects) > 1:
            return False, "project_ambiguous", _("Multiple MPP projects found with code '%s'.") % code
        return projects[0], False, False

    def _resolve_line(self, employee, project):
        lines = project.mpp_line_ids.filtered(lambda l: l.job_id == employee.x_position_job)
        if not lines:
            lines = self._find_similar_position_lines(employee, project)
        if employee.department_id and lines:
            department_lines = lines.filtered(lambda l: l.department_id == employee.department_id)
            if department_lines:
                lines = department_lines
        if len(lines) > 1:
            scored_lines = []
            for line in lines.filtered(lambda l: l.job_id):
                scored_lines.append((
                    self._position_similarity_score(employee.x_position_job.name, line.job_id.name),
                    line,
                ))
            if scored_lines:
                best_score = max(score for score, _line in scored_lines)
                best_lines = [line for score, line in scored_lines if score == best_score]
                if len(best_lines) == 1:
                    lines = self.env["project.master.position.line"].browse(best_lines[0].id)

        if not lines:
            return False, "line_not_found", _(
                "No MPP position line found for position '%(position)s' in project '%(project)s'."
            ) % {
                "position": employee.x_position_job.display_name,
                "project": project.project_code or project.project_name or "-",
            }
        if len(lines) > 1:
            return False, "line_ambiguous", _(
                "Multiple MPP position lines match position '%(position)s' in project '%(project)s'."
            ) % {
                "position": employee.x_position_job.display_name,
                "project": project.project_code or project.project_name or "-",
            }
        return lines[0], False, False

    def _normalize_position_name(self, name):
        raw_name = (name or "").strip()
        raw_name = re.sub(r"\([^)]*\)", " ", raw_name)
        raw_name = re.sub(r"\b[A-Z]{2,}(?:\s+[A-Z0-9]{2,})+\b", " ", raw_name)
        name = raw_name.lower().strip()
        phrase_replacements = {
            "coresite": "core site",
            "core-site": "core site",
            "subject matter expert": "subject matter expert",
        }
        for source, target in phrase_replacements.items():
            name = name.replace(source, target)
        name = re.sub(r"\b[a-z]{2,5}\s*-\s*\d+\b", " ", name)
        name = re.sub(r"[^a-z0-9]+", " ", name)
        replacements = {
            "engineering": "engineer",
            "enginer": "engineer",
            "technician": "technical",
            "operational": "operation",
            "eng": "engineer",
            "engr": "engineer",
            "te": "technical engineer",
            "bos": "business operation support",
            "sme": "subject matter expert",
        }
        ignored_tokens = {
            "ioh",
            "ncs",
            "pmt",
        }
        tokens = []
        for token in name.split():
            if token in ignored_tokens:
                continue
            token = replacements.get(token, token)
            if token:
                tokens.extend(token.split())
        normalized = " ".join(tokens)
        if normalized == "engineer":
            return "technical engineer"
        return normalized

    def _position_tokens(self, name):
        normalized = self._normalize_position_name(name)
        return [token[:7] for token in normalized.split() if token]

    def _position_looks_like(self, employee_position, line_position):
        employee_norm = self._normalize_position_name(employee_position)
        line_norm = self._normalize_position_name(line_position)
        if not employee_norm or not line_norm:
            return False
        if employee_norm == line_norm:
            return True
        if employee_norm in line_norm or line_norm in employee_norm:
            return True

        employee_tokens = set(self._position_tokens(employee_position))
        line_tokens = set(self._position_tokens(line_position))
        if not employee_tokens or not line_tokens:
            return False

        common = employee_tokens & line_tokens
        shortest = min(len(employee_tokens), len(line_tokens))
        return len(common) >= max(1, shortest - 1)

    def _position_similarity_score(self, employee_position, line_position):
        employee_norm = self._normalize_position_name(employee_position)
        line_norm = self._normalize_position_name(line_position)
        if not employee_norm or not line_norm:
            return 0
        if employee_norm == line_norm:
            return 100
        if employee_norm in line_norm or line_norm in employee_norm:
            return 90

        employee_tokens = set(self._position_tokens(employee_position))
        line_tokens = set(self._position_tokens(line_position))
        if not employee_tokens or not line_tokens:
            return 0

        common = employee_tokens & line_tokens
        if not common:
            return 0

        overlap = int((len(common) / max(len(employee_tokens | line_tokens), 1)) * 100)
        prefix_bonus = 10 if employee_norm.split()[:1] == line_norm.split()[:1] else 0
        return overlap + prefix_bonus

    def _find_similar_position_lines(self, employee, project):
        employee_position = employee.x_position_job.name
        scored_lines = []
        for line in project.mpp_line_ids.filtered(lambda l: l.job_id):
            score = self._position_similarity_score(employee_position, line.job_id.name)
            if score > 0:
                scored_lines.append((score, line))
        if not scored_lines:
            return project.mpp_line_ids.browse()

        max_score = max(score for score, _line in scored_lines)
        threshold = max(60, max_score)
        return self.env["project.master.position.line"].browse([
            line.id for score, line in scored_lines if score >= threshold
        ])

    def _prepare_line_vals(self, employee):
        project, project_status, project_note = self._resolve_project(employee)
        if project_status:
            return {
                "employee_id": employee.id,
                "project_id": False,
                "position_line_id": False,
                "status": project_status,
                "note": project_note,
                "apply_match": False,
            }

        line, line_status, line_note = self._resolve_line(employee, project)
        if line_status:
            return {
                "employee_id": employee.id,
                "project_id": project.id,
                "position_line_id": False,
                "status": line_status,
                "note": line_note,
                "apply_match": False,
            }

        if employee.mpp_project_id == project and employee.mpp_position_line_id == line:
            status = "already_linked"
            note = _("Employee is already linked to the matching MPP project and position line.")
        elif employee.mpp_project_id or employee.mpp_position_line_id:
            status = "update_link"
            note = _("Employee has an existing MPP link and will be updated to the matched project/line.")
        else:
            status = "matched"
            note = _("Exact project code and position match found.")

        return {
            "employee_id": employee.id,
            "project_id": project.id,
            "position_line_id": line.id,
            "status": status,
            "note": note,
            "apply_match": status in ("matched", "update_link", "already_linked"),
        }

    def action_load_matches(self):
        self.ensure_one()
        linked_employees = self.env["hr.employee"].sudo().search([
            ("mpp_position_line_id", "!=", False),
            ("active", "=", True),
            ("x_employee_status_actual", "=", "Active"),
        ])
        linked_employees._sync_mpp_budget_values_from_link()
        self.line_ids.unlink()
        line_values = []
        for employee in self._get_source_employees():
            vals = self._prepare_line_vals(employee)
            vals["wizard_id"] = self.id
            line_values.append(vals)
        if line_values:
            self.env["mpp.employee.reconciliation.wizard.line"].create(line_values)
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_sync_existing_mpp_employees(self):
        self.ensure_one()
        linked_employees = self.env["hr.employee"].sudo().search([
            ("mpp_position_line_id", "!=", False),
            ("active", "=", True),
            ("x_employee_status_actual", "=", "Active"),
        ])
        updated_count = linked_employees._sync_mpp_budget_values_from_link()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Sync Completed"),
                "message": _("%s existing MPP-linked employees were synchronized.") % updated_count,
                "type": "success",
                "sticky": False,
            },
        }

    def action_resync_consumed_budget(self):
        self.ensure_one()
        mpp_employees = self.env["hr.employee"].sudo().search([
            ("mpp_project_id", "!=", False),
            ("mpp_is_active", "=", True),
            ("active", "=", True),
            ("x_employee_status_actual", "=", "Active"),
        ])
        updated_count = mpp_employees._sync_mpp_budget_values_from_link()
        project_count = len(mpp_employees.mapped("mpp_project_id"))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Consumed Budget Resynced"),
                "message": _(
                    "%(employees)s active MPP employees were checked and %(projects)s projects will use the refreshed employee budget values."
                ) % {
                    "employees": updated_count,
                    "projects": project_count,
                },
                "type": "success",
                "sticky": False,
            },
        }

    def action_apply_matches(self):
        self.ensure_one()
        selected_lines = self.line_ids.filtered(lambda l: l.apply_match)
        valid_lines = selected_lines.filtered(
            lambda l: l.status in ("matched", "update_link", "already_linked") and l.project_id and l.position_line_id
        )
        if not valid_lines:
            raise UserError(_("There are no valid matched employees selected to apply."))

        for line in valid_lines:
            salary_budget = line.employee_id.mpp_salary_budget or line.position_line_id.budget_per_head
            line.employee_id.sudo().write({
                "mpp_project_id": line.project_id.id,
                "mpp_position_line_id": line.position_line_id.id,
                "mpp_budget_per_head": line.position_line_id.budget_per_head,
                "mpp_salary_budget": salary_budget,
                "mpp_budget_source": "reconciliation",
                "mpp_is_active": True,
            })

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Reconciliation Complete"),
                "message": _("%s employee MPP links have been updated.") % len(valid_lines),
                "type": "success",
                "sticky": False,
                "next": {"type": "ir.actions.act_window_close"},
            },
        }

    def action_export_matches(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("There is no loaded reconciliation data to export."))

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Apply Match",
            "Employee",
            "NIK",
            "Employee Project Code",
            "Employee Project Name",
            "Employee Position",
            "Current MPP Project",
            "Current MPP Position Line",
            "Matched MPP Project",
            "Matched Position Line",
            "Status",
            "Information",
        ])
        status_labels = dict(self.env["mpp.employee.reconciliation.wizard.line"]._fields["status"].selection)

        for line in self.line_ids.sorted(lambda l: (l.employee_project_code or "", l.employee_id.name or "")):
            writer.writerow([
                "Yes" if line.apply_match else "No",
                line.employee_id.name or "",
                line.employee_nik or "",
                line.employee_project_code or "",
                line.employee_project_name or "",
                line.employee_position_job_id.display_name or "",
                line.current_mpp_project_id.display_name or "",
                line.current_mpp_position_line_id.display_name or "",
                line.project_id.display_name or "",
                line.position_line_id.display_name or "",
                status_labels.get(line.status, line.status or ""),
                line.note or "",
            ])

        filename = "employee_reconciliation_%s.csv" % fields.Datetime.now().strftime("%Y%m%d_%H%M%S")
        attachment = self.env["ir.attachment"].sudo().create({
            "name": filename,
            "type": "binary",
            "datas": base64.b64encode(output.getvalue().encode("utf-8")),
            "mimetype": "text/csv",
            "res_model": self._name,
            "res_id": self.id,
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % attachment.id,
            "target": "self",
        }


class MppEmployeeReconciliationWizardLine(models.TransientModel):
    _name = "mpp.employee.reconciliation.wizard.line"
    _description = "MPP Employee Reconciliation Wizard Line"
    _order = "employee_id"

    wizard_id = fields.Many2one("mpp.employee.reconciliation.wizard", required=True, ondelete="cascade")
    apply_match = fields.Boolean(string="Apply")
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True, readonly=True)
    employee_nik = fields.Char(string="NIK", related="employee_id.x_nik_karyawan", readonly=True)
    employee_project_code = fields.Char(string="Employee Project Code", related="employee_id.x_project_code", readonly=True)
    employee_project_name = fields.Char(string="Employee Project Name", related="employee_id.x_project_name", readonly=True)
    employee_position_job_id = fields.Many2one("hr.job", string="Employee Position", related="employee_id.x_position_job", readonly=True)
    current_mpp_project_id = fields.Many2one("project.master", string="Current MPP Project", related="employee_id.mpp_project_id", readonly=True)
    current_mpp_position_line_id = fields.Many2one("project.master.position.line", string="Current MPP Position Line", related="employee_id.mpp_position_line_id", readonly=True)
    project_id = fields.Many2one("project.master", string="Matched MPP Project", readonly=True)
    position_line_id = fields.Many2one("project.master.position.line", string="Matched Position Line", readonly=True)
    status = fields.Selection(
        [
            ("matched", "Matched"),
            ("update_link", "Update Existing Link"),
            ("already_linked", "Already Linked"),
            ("project_not_found", "Project Not Found"),
            ("project_ambiguous", "Project Ambiguous"),
            ("line_not_found", "Position Line Not Found"),
            ("line_ambiguous", "Position Line Ambiguous"),
        ],
        string="Status",
        readonly=True,
        required=True,
    )
    note = fields.Text(string="Information", readonly=True)
