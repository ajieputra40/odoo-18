# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MppOverbudgetRequest(models.Model):
    _name = "mpp.overbudget.request"
    _description = "MPP Over Budget Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(default="New", readonly=True, copy=False)
    applicant_id = fields.Many2one("hr.applicant", required=True, ondelete="cascade")
    project_id = fields.Many2one("project.master", required=True, ondelete="cascade")
    position_line_id = fields.Many2one("project.master.position.line", required=True, ondelete="cascade")
    requested_by_id = fields.Many2one("res.users", default=lambda self: self.env.user, required=True)
    current_project_budget = fields.Float(readonly=True)
    current_gross_budget = fields.Float(readonly=True)
    requested_cost = fields.Float(required=True)
    overbudget_amount = fields.Float(required=True)
    reason = fields.Text(required=True)
    request_scope = fields.Selection(
        [("project", "Project Budget"), ("gross", "Gross Budget / Head")],
        default="project",
        required=True,
        tracking=True,
    )
    approver_id = fields.Many2one("res.users", readonly=True, copy=False)
    approved_date = fields.Datetime(readonly=True, copy=False)
    state = fields.Selection(
        [
            ("pending_pmo", "Pending PMO Approval"),
            ("pending_hr", "Pending HR Manager Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="pending_pmo",
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("request_scope") == "gross":
                vals.setdefault("state", "pending_hr")
            else:
                vals.setdefault("state", "pending_pmo")
        records = super().create(vals_list)
        for rec in records:
            if rec.name == "New":
                rec.name = "OBR/%s" % rec.id
        return records

    def _create_pmo_request_if_needed(self):
        self.ensure_one()
        existing = self.search([
            ("applicant_id", "=", self.applicant_id.id),
            ("request_scope", "=", "project"),
            ("state", "=", "pending_pmo"),
        ], limit=1)
        if existing:
            return existing
        monthly_amount = self.applicant_id._get_mpp_amount()
        project = self.project_id
        line = self.position_line_id
        amount = line._get_budget_commitment_amount(monthly_amount) if line else monthly_amount
        overbudget_amount = max(amount - min(project.mpp_available_budget, line.available_budget), 0.0)
        if overbudget_amount <= 0:
            return False
        return self.create({
            "applicant_id": self.applicant_id.id,
            "project_id": project.id,
            "position_line_id": line.id,
            "current_project_budget": project.mpp_total_budget,
            "requested_cost": amount,
            "overbudget_amount": overbudget_amount,
            "reason": _("Auto-created after gross budget approval because total MPP budget is still insufficient."),
            "request_scope": "project",
            "state": "pending_pmo",
        })

    def action_approve(self):
        for rec in self:
            local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
            if rec.state not in ("pending_pmo", "pending_hr"):
                continue
            if rec.request_scope == "gross":
                if not self.env.user.has_group("mpp_project_budget.group_mpp_hr_manager"):
                    raise UserError(_("Only HR Manager can approve gross budget requests."))
            else:
                if not self.env.user.has_group("mpp_project_budget.group_mpp_pmo"):
                    raise UserError(_("Only users in the PMO group can approve project over-budget requests."))

            if rec.request_scope == "project":
                rec.project_id.mpp_total_budget += rec.overbudget_amount
            rec.write({
                "state": "approved",
                "approver_id": self.env.user.id,
                "approved_date": fields.Datetime.now(),
            })
            if rec.request_scope == "project":
                rec.project_id.message_post(
                    body=_(
                        "<b>Date Time:</b> %s<br/>"
                        "Project over budget request approved for applicant %s. Project budget increased by %.2f. Available budget is now %.2f."
                    ) % (local_dt, rec.applicant_id.partner_name, rec.overbudget_amount, rec.project_id.mpp_available_budget)
                )
                continue

            amount = rec.applicant_id._get_mpp_amount()
            if amount and rec.applicant_id.mpp_project_id.mpp_available_budget >= amount and rec.applicant_id.mpp_position_line_id.available_budget >= amount:
                contract_stage = rec.applicant_id._find_stage_by_name("contract proposal", rec.applicant_id.job_id)
                if contract_stage and not rec.applicant_id._is_stage(rec.applicant_id.stage_id, "contract proposal"):
                    rec.applicant_id.stage_id = contract_stage
                rec.applicant_id.message_post(
                    body=_(
                        "<b>Date Time:</b> %s<br/>Gross budget request approved by HR Manager. Applicant can continue to Contract Proposal."
                    ) % local_dt
                )
            else:
                pmo_request = rec._create_pmo_request_if_needed()
                rec.applicant_id.message_post(
                    body=_(
                        "<b>Date Time:</b> %s<br/>Gross budget request approved by HR Manager, but total MPP budget is still insufficient.%s"
                    ) % (
                        local_dt,
                        _(" PMO approval request %s has been created.") % pmo_request.name if pmo_request else ""
                    )
                )

    def action_reject(self):
        for rec in self:
            if rec.state not in ("pending_pmo", "pending_hr"):
                continue
            if rec.request_scope == "gross":
                if not self.env.user.has_group("mpp_project_budget.group_mpp_hr_manager"):
                    raise UserError(_("Only HR Manager can reject gross budget requests."))
            else:
                if not self.env.user.has_group("mpp_project_budget.group_mpp_pmo"):
                    raise UserError(_("Only users in the PMO group can reject project over-budget requests."))
            rec.write({
                "state": "rejected",
                "approver_id": self.env.user.id,
                "approved_date": fields.Datetime.now(),
            })
            if rec.applicant_id.stage_id and rec.applicant_id._is_stage(rec.applicant_id.stage_id, "contract proposal"):
                second_stage = rec.applicant_id._find_stage_by_name("second interview & test kompetensi", rec.applicant_id.job_id)
                if second_stage:
                    rec.applicant_id.stage_id = second_stage
