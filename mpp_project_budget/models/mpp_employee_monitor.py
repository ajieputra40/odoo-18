# -*- coding: utf-8 -*-
from odoo import fields, models, tools


class MppEmployeeMonitor(models.Model):
    _name = "mpp.employee.monitor"
    _description = "MPP Employee Monitor"
    _auto = False
    _rec_name = "employee_id"
    _order = "mpp_project_code, name, id"

    employee_id = fields.Many2one("hr.employee", string="Employee", readonly=True)
    name = fields.Char(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    department_id = fields.Many2one("hr.department", readonly=True)
    job_id = fields.Many2one("hr.job", readonly=True)
    work_email = fields.Char(readonly=True)
    mpp_project_id = fields.Many2one("project.master", string="MPP Project", readonly=True)
    mpp_position_line_id = fields.Many2one("project.master.position.line", string="MPP Position Line", readonly=True)
    mpp_currency_id = fields.Many2one("res.currency", string="MPP Currency", readonly=True)
    mpp_project_code = fields.Char(string="Project Code", readonly=True)
    mpp_project_name = fields.Char(string="Project Name", readonly=True)
    mpp_budget_source = fields.Selection(
        [
            ("applicant", "Applicant"),
            ("recruitment", "Recruitment Form"),
            ("reconciliation", "Employee Reconciliation"),
        ],
        string="MPP Budget Source",
        readonly=True,
    )
    mpp_is_active = fields.Boolean(string="Active on MPP", readonly=True)
    mpp_budget_per_head = fields.Monetary(string="MPP Budget per Head / Month", currency_field="mpp_currency_id", readonly=True)
    mpp_salary_budget = fields.Monetary(string="MPP Salary / Cost", currency_field="mpp_currency_id", readonly=True)
    mpp_project_total_budget = fields.Monetary(string="Project Total Budget", currency_field="mpp_currency_id", readonly=True)
    mpp_project_consumed_budget = fields.Monetary(string="Project Consumed Budget", currency_field="mpp_currency_id", readonly=True)
    mpp_project_available_budget = fields.Monetary(string="Project Available Budget", currency_field="mpp_currency_id", readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    e.id AS id,
                    e.id AS employee_id,
                    e.name AS name,
                    e.company_id AS company_id,
                    e.department_id AS department_id,
                    e.job_id AS job_id,
                    e.work_email AS work_email,
                    e.mpp_project_id AS mpp_project_id,
                    e.mpp_position_line_id AS mpp_position_line_id,
                    e.mpp_currency_id AS mpp_currency_id,
                    e.mpp_project_code AS mpp_project_code,
                    e.mpp_project_name AS mpp_project_name,
                    e.mpp_budget_source AS mpp_budget_source,
                    e.mpp_is_active AS mpp_is_active,
                    e.mpp_budget_per_head AS mpp_budget_per_head,
                    e.mpp_salary_budget AS mpp_salary_budget,
                    e.mpp_project_total_budget AS mpp_project_total_budget,
                    e.mpp_project_consumed_budget AS mpp_project_consumed_budget,
                    e.mpp_project_available_budget AS mpp_project_available_budget
                FROM hr_employee e
                WHERE e.mpp_project_id IS NOT NULL
                  AND (
                    COALESCE(e.mpp_project_code, '') <> ''
                    OR COALESCE(e.mpp_budget_per_head, 0) <> 0
                    OR COALESCE(e.mpp_salary_budget, 0) <> 0
                  )
            )
            """
            % self._table
        )
