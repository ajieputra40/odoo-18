# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MppOverbudgetWizard(models.TransientModel):
    _name = "mpp.overbudget.wizard"
    _description = "MPP Over Budget Decision"

    applicant_id = fields.Many2one("hr.applicant", required=True)
    project_id = fields.Many2one("project.master", required=True, readonly=True)
    position_line_id = fields.Many2one("project.master.position.line", required=True, readonly=True)
    requested_cost = fields.Float(required=True, readonly=True)
    project_available_budget = fields.Float(readonly=True)
    line_available_budget = fields.Float(readonly=True)
    overbudget_amount = fields.Float(readonly=True)
    reason = fields.Text(string="Approval Reason")

    @api.model
    def default_get(self, fields_list):
        vals = super().default_get(fields_list)
        applicant = self.env["hr.applicant"].browse(self.env.context.get("default_applicant_id"))
        if applicant:
            monthly_amount = applicant._get_mpp_amount()
            project = applicant.mpp_project_id
            line = applicant.mpp_position_line_id
            amount = line._get_budget_commitment_amount(monthly_amount) if line else monthly_amount
            vals.update({
                "applicant_id": applicant.id,
                "project_id": project.id,
                "position_line_id": line.id,
                "requested_cost": amount,
                "project_available_budget": project.mpp_available_budget,
                "line_available_budget": line.available_budget,
                "overbudget_amount": max(amount - min(project.mpp_available_budget, line.available_budget), 0.0),
            })
        return vals

    def action_back_to_second_interview(self):
        self.ensure_one()
        second_stage = self.applicant_id._find_stage_by_name("second interview & test kompetensi", self.applicant_id.job_id)
        if not second_stage:
            raise UserError(_("Second Interview stage was not found for this job."))
        self.applicant_id.stage_id = second_stage
        return {"type": "ir.actions.act_window_close"}

    def action_request_approval(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_("Please fill Approval Reason."))
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
        self.env["mpp.overbudget.request"].create({
            "applicant_id": self.applicant_id.id,
            "project_id": self.project_id.id,
            "position_line_id": self.position_line_id.id,
            "current_project_budget": self.project_id.mpp_total_budget,
            "requested_cost": self.requested_cost,
            "overbudget_amount": self.overbudget_amount,
            "reason": self.reason,
        })
        self.project_id.message_post(
            body=_("<b>Date Time:</b> %s<br/>Over budget approval requested for applicant %s. Reason: %s") % (
                local_dt,
                self.applicant_id.partner_name,
                self.reason,
            )
        )
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Approval Requested"),
                "message": _("Over-budget request has been sent to PMO for approval."),
                "sticky": False,
                "type": "warning",
            },
        }
