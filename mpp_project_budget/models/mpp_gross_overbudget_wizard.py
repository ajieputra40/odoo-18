# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MppGrossOverbudgetWizard(models.TransientModel):
    _name = "mpp.gross.overbudget.wizard"
    _description = "MPP Gross Budget Decision"

    applicant_id = fields.Many2one("hr.applicant", required=True)
    project_id = fields.Many2one("project.master", required=True, readonly=True)
    position_line_id = fields.Many2one("project.master.position.line", required=True, readonly=True)
    requested_cost = fields.Float(required=True, readonly=True)
    gross_budget_per_head = fields.Float(readonly=True)
    overbudget_amount = fields.Float(readonly=True)
    reason = fields.Text(string="Approval Reason")

    @api.model
    def default_get(self, fields_list):
        vals = super().default_get(fields_list)
        applicant = self.env["hr.applicant"].browse(self.env.context.get("default_applicant_id"))
        if applicant:
            amount = applicant._get_mpp_amount()
            gross_budget = applicant.mpp_gross_budget_per_head or 0.0
            vals.update({
                "applicant_id": applicant.id,
                "project_id": applicant.mpp_project_id.id,
                "position_line_id": applicant.mpp_position_line_id.id,
                "requested_cost": amount,
                "gross_budget_per_head": gross_budget,
                "overbudget_amount": max(amount - gross_budget, 0.0),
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
            "current_gross_budget": self.gross_budget_per_head,
            "requested_cost": self.requested_cost,
            "overbudget_amount": self.overbudget_amount,
            "reason": self.reason,
            "request_scope": "gross",
            "state": "pending_hr",
        })
        self.applicant_id.message_post(
            body=_("<b>Date Time:</b> %s<br/>Gross budget approval requested. Requested cost %.2f exceeds gross budget %.2f. Reason: %s")
            % (local_dt, self.requested_cost, self.gross_budget_per_head, self.reason)
        )
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Approval Requested"),
                "message": _("Gross budget request has been sent to HR Manager for approval."),
                "sticky": False,
                "type": "warning",
            },
        }
