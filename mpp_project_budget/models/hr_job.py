# -*- coding: utf-8 -*-
from odoo import fields, models


class HrJob(models.Model):
    _inherit = "hr.job"

    mpp_position_line_id = fields.Many2one(
        "project.master.position.line",
        string="MPP Position Line",
        copy=False,
        readonly=True,
    )
    mpp_project_id = fields.Many2one(
        "project.master",
        string="MPP Project",
        related="mpp_position_line_id.project_id",
        store=True,
        readonly=True,
    )
    mpp_currency_id = fields.Many2one(
        "res.currency",
        related="mpp_project_id.mpp_currency_id",
        store=True,
        readonly=True,
    )
    mpp_budget_per_head = fields.Monetary(
        related="mpp_position_line_id.budget_per_head",
        string="Budget per Head / Month",
        currency_field="mpp_currency_id",
        readonly=True,
    )
    mpp_monthly_budget = fields.Monetary(
        related="mpp_position_line_id.monthly_budget",
        string="Monthly Budget",
        currency_field="mpp_currency_id",
        readonly=True,
    )
    mpp_total_budget = fields.Monetary(
        related="mpp_position_line_id.total_budget",
        string="Total Budget",
        currency_field="mpp_currency_id",
        readonly=True,
    )
    mpp_is_simple_job = fields.Boolean(compute="_compute_mpp_is_simple_job")

    def _compute_mpp_is_simple_job(self):
        for rec in self:
            rec.mpp_is_simple_job = bool(rec.mpp_position_line_id)
