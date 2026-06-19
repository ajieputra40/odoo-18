from odoo import _, api, fields, models
from odoo.exceptions import UserError


class IdpOpexRequest(models.Model):
    _name = "idp.opex.request"
    _description = "Continental Power E-OPEX Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(default="New", readonly=True, copy=False, tracking=True)
    requester_user_id = fields.Many2one("res.users", default=lambda self: self.env.user, required=True, tracking=True)
    requester_employee_id = fields.Many2one("hr.employee", tracking=True)

    activity_id = fields.Many2one("idp.opex.activity", required=True, tracking=True)
    period_id = fields.Many2one("idp.opex.period", required=True, tracking=True)
    police_number = fields.Char(required=True, tracking=True)
    request_amount = fields.Float(required=True, tracking=True)
    request_note = fields.Text()

    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved Request"),
        ("rejected", "Rejected"),
        ("transferred", "Transferred"),
        ("settlement_submitted", "Settlement Submitted"),
        ("completed", "Completed"),
    ], default="draft", tracking=True)

    admin_note = fields.Text()

    approved_by = fields.Many2one("res.users", readonly=True)
    approved_date = fields.Datetime(readonly=True)

    transfer_amount = fields.Float(tracking=True)
    transfer_date = fields.Datetime(tracking=True)
    transfer_reference = fields.Char(tracking=True)
    transfer_proof_attachment_ids = fields.Many2many(
        "ir.attachment",
        "idp_opex_transfer_attachment_rel",
        "request_id",
        "attachment_id",
        string="Transfer Proof",
    )

    settlement_line_ids = fields.One2many("idp.opex.settlement", "request_id")
    settlement_submitted_date = fields.Datetime(readonly=True)

    total_settlement_submitted = fields.Float(compute="_compute_settlement_totals", store=True)
    total_settlement_approved = fields.Float(compute="_compute_settlement_totals", store=True)
    balance_remaining = fields.Float(compute="_compute_balance_remaining", store=True)

    _sql_constraints = [
        ("idp_opex_request_name_uniq", "unique(name)", "OPEX number must be unique."),
    ]

    @api.depends("settlement_line_ids.amount", "settlement_line_ids.state")
    def _compute_settlement_totals(self):
        for rec in self:
            rec.total_settlement_submitted = sum(rec.settlement_line_ids.filtered(lambda x: x.state in ("submitted", "approved")).mapped("amount"))
            rec.total_settlement_approved = sum(rec.settlement_line_ids.filtered(lambda x: x.state == "approved").mapped("amount"))

    @api.depends("transfer_amount", "total_settlement_approved")
    def _compute_balance_remaining(self):
        for rec in self:
            rec.balance_remaining = (rec.transfer_amount or 0.0) - (rec.total_settlement_approved or 0.0)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("idp.opex.request") or "New"
            if vals.get("requester_user_id") and not vals.get("requester_employee_id"):
                emp = self.env["hr.employee"].search([("user_id", "=", vals["requester_user_id"])], limit=1)
                vals["requester_employee_id"] = emp.id
        return super().create(vals_list)

    def action_submit_request(self):
        for rec in self:
            if rec.request_amount <= 0:
                raise UserError(_("Request amount must be greater than zero."))
            rec.state = "submitted"

    def action_admin_approve_request(self):
        self.write({"state": "approved", "approved_by": self.env.user.id, "approved_date": fields.Datetime.now()})

    def action_admin_reject_request(self):
        self.write({"state": "rejected"})

    def action_admin_mark_transferred(self):
        for rec in self:
            if rec.state != "approved":
                raise UserError(_("Only approved request can be transferred."))
            if rec.transfer_amount <= 0:
                raise UserError(_("Transfer amount must be greater than zero."))
            if not rec.transfer_proof_attachment_ids:
                raise UserError(_("Please upload transfer proof first."))
            rec.state = "transferred"
            if not rec.transfer_date:
                rec.transfer_date = fields.Datetime.now()

    def action_submit_settlement(self):
        for rec in self:
            if rec.state != "transferred":
                raise UserError(_("Settlement can be submitted only after transfer."))
            lines = rec.settlement_line_ids.filtered(lambda x: x.state == "draft")
            if not lines:
                raise UserError(_("Please add settlement lines before submitting."))
            for line in lines:
                line._validate_before_submit()
                line.state = "submitted"
            rec.state = "settlement_submitted"
            rec.settlement_submitted_date = fields.Datetime.now()

    def action_admin_approve_all_settlement(self):
        for rec in self:
            submitted = rec.settlement_line_ids.filtered(lambda x: x.state == "submitted")
            if not submitted:
                raise UserError(_("No submitted settlement lines to approve."))
            submitted.write({"state": "approved", "approved_by": self.env.user.id, "approved_date": fields.Datetime.now()})
            rec.state = "completed"

    def action_admin_reject_all_settlement(self):
        for rec in self:
            submitted = rec.settlement_line_ids.filtered(lambda x: x.state == "submitted")
            if not submitted:
                raise UserError(_("No submitted settlement lines to reject."))
            submitted.write({"state": "rejected"})
            rec.state = "transferred"


class IdpOpexSettlement(models.Model):
    _name = "idp.opex.settlement"
    _description = "Continental Power E-OPEX Settlement"
    _order = "id desc"

    request_id = fields.Many2one("idp.opex.request", required=True, ondelete="cascade")
    activity_id = fields.Many2one("idp.opex.activity", required=True)
    expense_type_id = fields.Many2one("idp.opex.expense.type", required=True)
    period_id = fields.Many2one("idp.opex.period", required=True)
    amount = fields.Float(required=True)
    description = fields.Text()
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "idp_opex_settlement_attachment_rel",
        "settlement_id",
        "attachment_id",
        string="Expense Photos",
    )
    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ], default="draft")
    approved_by = fields.Many2one("res.users", readonly=True)
    approved_date = fields.Datetime(readonly=True)

    def _validate_before_submit(self):
        for rec in self:
            if rec.amount <= 0:
                raise UserError(_("Settlement amount must be greater than zero."))
            if not rec.attachment_ids:
                raise UserError(_("Please upload expense photo for settlement line."))
