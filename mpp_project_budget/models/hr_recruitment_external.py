# -*- coding: utf-8 -*-
import uuid

from odoo import fields, models, _
from odoo.exceptions import UserError


class HrRecruitmentExternal(models.Model):
    _inherit = "hr.recruitment.external"

    stage = fields.Selection(
        selection_add=[("contract_proposal", "Contract Proposal")],
        ondelete={"contract_proposal": "set default"},
    )
    mpp_project_id = fields.Many2one("project.master", string="MPP Project", index=True)
    mpp_position_line_id = fields.Many2one(
        "project.master.position.line",
        string="MPP Position Line",
        domain="[('project_id', '=', mpp_project_id)]",
        index=True,
    )
    mpp_currency_id = fields.Many2one(
        related="mpp_project_id.mpp_currency_id",
        string="MPP Currency",
        readonly=True,
        store=True,
    )
    mpp_gross_budget_per_head = fields.Monetary(
        related="mpp_position_line_id.gross_budget_per_head",
        string="MPP Gross Budget / Head",
        currency_field="mpp_currency_id",
        readonly=True,
        store=True,
        help="Informational gross budget from MPP position line. Not used as a hard validation limit.",
    )
    applicant_id = fields.Many2one("hr.applicant", string="Applicant", index=True, copy=False)
    access_token = fields.Char(copy=False, index=True)
    mpp_salary_offer = fields.Float(
        string="MPP Salary Offer",
        help="Budget amount to reserve once the candidate reaches contract proposal.",
    )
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

    def _sync_mpp_project_context(self):
        for rec in self:
            if not rec.mpp_project_id:
                continue
            vals = {}
            project_name = rec.mpp_project_id.project_name or rec.mpp_project_id.project_code
            region_name = rec.mpp_project_id.mpp_region_id.name if rec.mpp_project_id.mpp_region_id else False
            if project_name and rec.project != project_name:
                vals["project"] = project_name
            if region_name and rec.region != region_name:
                vals["region"] = region_name
            if vals:
                super(HrRecruitmentExternal, rec).write(vals)

    def _prepare_mpp_employee_vals(self):
        self.ensure_one()
        budget_amount = (
            self.mpp_salary_offer
            or self.total
            or self.gaji_pokok
            or (self.applicant_id.mpp_salary_cost if self.applicant_id else 0.0)
        )
        source = "recruitment"
        if self.applicant_id and self.applicant_id.mpp_salary_cost and not (self.mpp_salary_offer or self.total or self.gaji_pokok):
            source = "applicant"
        return {
            "mpp_project_id": self.mpp_project_id.id or False,
            "mpp_position_line_id": self.mpp_position_line_id.id or False,
            "mpp_budget_per_head": self.mpp_position_line_id.budget_per_head if self.mpp_position_line_id else 0.0,
            "mpp_salary_budget": budget_amount,
            "mpp_budget_source": source if budget_amount else False,
        }

    def _get_mpp_budget_amount(self, vals=None):
        self.ensure_one()
        vals = vals or {}
        return (
            vals.get("mpp_salary_offer")
            or self.mpp_salary_offer
            or vals.get("total")
            or self.total
            or vals.get("gaji_pokok")
            or self.gaji_pokok
        )

    def _get_mpp_reservation_amount(self, vals=None):
        self.ensure_one()
        vals = vals or {}
        manual_amount = vals.get("mpp_reserved_amount")
        if manual_amount is None:
            manual_amount = self.mpp_reserved_amount
        if manual_amount:
            return manual_amount
        monthly_amount = self._get_mpp_budget_amount(vals=vals)
        if not monthly_amount:
            return 0.0
        return self.mpp_position_line_id._get_budget_commitment_amount(monthly_amount)

    def _reserve_mpp_budget(self, vals=None):
        for rec in self:
            if rec.mpp_budget_state == "reserved":
                continue
            if not rec.mpp_project_id or not rec.mpp_position_line_id:
                raise UserError(_("Set MPP Project and MPP Position Line before moving to Contract Proposal."))
            amount = rec._get_mpp_reservation_amount(vals=vals)
            if not amount:
                raise UserError(_("Set MPP Reserved Amount or MPP Salary Offer before moving to Contract Proposal."))
            rec.mpp_position_line_id._check_budget_available(amount)
            rec.write({
                "mpp_reserved_amount": amount,
                "mpp_budget_state": "reserved",
            })

    def _consume_mpp_budget(self):
        for rec in self:
            if rec.mpp_budget_state == "consumed":
                continue
            if rec.mpp_budget_state == "none":
                applicant = rec.applicant_id
                if applicant and applicant.mpp_budget_state in ("reserved", "consumed"):
                    rec.write({
                        "mpp_reserved_amount": applicant.mpp_reserved_amount or rec._get_mpp_reservation_amount(),
                        "mpp_budget_state": "consumed",
                    })
                    continue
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

    def _handle_mpp_stage_transition(self, old_stage, new_stage, vals=None):
        self.ensure_one()
        if old_stage != "contract_proposal" and new_stage == "contract_proposal":
            self._reserve_mpp_budget(vals=vals)
            return
        if new_stage in ("complete", "sent") and self.mpp_budget_state != "consumed":
            self._consume_mpp_budget()
            return
        if old_stage == "contract_proposal" and new_stage not in ("contract_proposal", "complete", "sent"):
            self._release_mpp_budget()
            return
        if new_stage == "cancel_join":
            self._release_mpp_budget()

    @staticmethod
    def _extract_stage(vals, current_stage):
        return vals.get("stage", current_stage)

    @staticmethod
    def _extract_mpp_project(vals, current_project):
        return vals.get("mpp_project_id") or (current_project.id if current_project else False)

    def _check_mpp_consistency(self):
        for rec in self:
            if rec.mpp_position_line_id and rec.mpp_project_id and rec.mpp_position_line_id.project_id != rec.mpp_project_id:
                raise UserError(_("MPP Position Line must belong to the selected MPP Project."))

    def _ensure_access_token(self):
        for rec in self:
            if not rec.access_token:
                rec.access_token = uuid.uuid4().hex

    def create(self, vals):
        rec = super().create(vals)
        rec._check_mpp_consistency()
        rec._sync_mpp_project_context()
        stage = self._extract_stage(vals, rec.stage)
        project_id = self._extract_mpp_project(vals, rec.mpp_project_id)
        if stage == "contract_proposal" and project_id:
            rec._reserve_mpp_budget(vals=vals)
        elif stage in ("complete", "sent") and project_id:
            rec._consume_mpp_budget()
        return rec

    def write(self, vals):
        previous = {rec.id: rec.stage for rec in self}
        res = super().write(vals)
        for rec in self:
            rec._check_mpp_consistency()
            rec._sync_mpp_project_context()
            new_stage = self._extract_stage(vals, rec.stage)
            rec._handle_mpp_stage_transition(previous.get(rec.id), new_stage, vals=vals)
        return res

    def action_create_employee_odoo(self):
        result = super().action_create_employee_odoo()
        for rec in self:
            if rec.odoo_employee_id:
                rec.odoo_employee_id.sudo().write(rec._prepare_mpp_employee_vals())
            if rec.mpp_position_line_id and rec.mpp_budget_state != "consumed":
                rec._consume_mpp_budget()
            if rec.applicant_id and rec.applicant_id.mpp_budget_state == "reserved":
                rec.applicant_id.write({
                    "mpp_budget_state": "released",
                    "mpp_reserved_amount": 0.0,
                })
        return result
