from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class AventisOpexRequest(models.Model):
    _name = "aventis.opex.request"
    _description = "Aventis E-OPEX Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    _REQUEST_TYPE_SELECTION = [
        ("cash_request", "Cash Request"),
        ("special_request", "Special Request"),
        ("security_tips_request", "Security Tips Request"),
        ("casual_wages_request", "Casual Wages Request"),
        ("material_rectification_request", "Material Rectification Request"),
        ("fuel_vehicle_request", "Fuel Vehicle Request"),
    ]

    @api.model
    def _default_requester_employee(self):
        return self.env.user.employee_id

    @api.model
    def _default_project_name(self):
        return self.env.user.employee_id.x_project_name or False

    name = fields.Char(default="New", readonly=True, copy=False, tracking=True)
    requester_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
        readonly=True,
    )
    requester_employee_id = fields.Many2one("hr.employee", tracking=True, readonly=True, default=_default_requester_employee)
    project_name = fields.Char(required=True, tracking=True, default=_default_project_name)
    pm_id = fields.Many2one("aventis.opex.pm", string="PM", required=True, tracking=True)
    request_type = fields.Selection(_REQUEST_TYPE_SELECTION, required=True, tracking=True)
    request_amount = fields.Float(required=True, tracking=True)
    activity = fields.Char(required=True, tracking=True)
    period = fields.Char(required=True, tracking=True)
    police_number_id = fields.Many2one(
        "aventis.opex.police.number",
        string="Police Number",
        required=True,
        tracking=True,
        domain="[('employee_id', '=', requester_employee_id), ('active', '=', True)]",
    )
    request_description = fields.Text(required=True, tracking=True)

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("l1_approved", "L1 Approved"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("settlement_submitted", "Settlement Submitted"),
            ("settlement_returned", "Settlement Returned"),
            ("completed", "Completed"),
        ],
        default="draft",
        tracking=True,
    )

    l1_approved_by = fields.Many2one("res.users", readonly=True, tracking=True)
    l1_approved_date = fields.Datetime(readonly=True, tracking=True)
    l2_approved_by = fields.Many2one("res.users", readonly=True, tracking=True)
    l2_approved_date = fields.Datetime(readonly=True, tracking=True)
    reviewed_by = fields.Many2one("res.users", readonly=True, tracking=True)
    reviewed_date = fields.Datetime(readonly=True, tracking=True)
    admin_note = fields.Text(tracking=True)
    rejection_reason = fields.Text(tracking=True)
    settlement_review_note = fields.Text(tracking=True)

    settlement_line_ids = fields.One2many("aventis.opex.settlement.line", "request_id", string="Settlement Sites")
    kilometer_before = fields.Float(tracking=True)
    kilometer_after = fields.Float(tracking=True)
    settlement_evidence_attachment_ids = fields.Many2many(
        "ir.attachment",
        "aventis_opex_settlement_attachment_rel",
        "request_id",
        "attachment_id",
        string="Settlement Evidence",
    )
    settlement_note = fields.Text(tracking=True)
    settlement_submitted_date = fields.Datetime(readonly=True, tracking=True)

    total_site_count = fields.Integer(compute="_compute_settlement_summary", store=True)
    total_settlement_lines = fields.Integer(compute="_compute_settlement_summary", store=True)

    _sql_constraints = [
        ("aventis_opex_request_name_uniq", "unique(name)", "Request number must be unique."),
    ]

    @api.depends("settlement_line_ids")
    def _compute_settlement_summary(self):
        for rec in self:
            rec.total_settlement_lines = len(rec.settlement_line_ids)
            rec.total_site_count = len(rec.settlement_line_ids.filtered(lambda x: x.site_id))

    @api.onchange("requester_user_id")
    def _onchange_requester_user(self):
        for rec in self:
            rec._sync_requester_defaults()

    def _sync_requester_defaults(self):
        for rec in self:
            employee = rec.requester_user_id.employee_id
            rec.requester_employee_id = employee
            if employee and employee.x_project_name:
                rec.project_name = employee.x_project_name
            else:
                rec.project_name = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("aventis.opex.request") or "New"
            if vals.get("requester_user_id") and not vals.get("requester_employee_id"):
                employee = self.env["hr.employee"].search([("user_id", "=", vals["requester_user_id"])], limit=1)
                vals["requester_employee_id"] = employee.id
                if employee and employee.x_project_name and not vals.get("project_name"):
                    vals["project_name"] = employee.x_project_name
        return super().create(vals_list)

    def write(self, vals):
        old_states = {rec.id: rec.state for rec in self}
        result = super().write(vals)
        for rec in self:
            old_state = old_states.get(rec.id)
            if vals.get("state") and old_state != rec.state:
                rec._notify_state_change(old_state)
        return result

    @api.constrains("request_amount")
    def _check_request_amount(self):
        for rec in self:
            if rec.request_amount <= 0:
                raise ValidationError(_("Request amount must be greater than zero."))

    @api.constrains("kilometer_before", "kilometer_after")
    def _check_kilometer(self):
        for rec in self:
            if rec.kilometer_before and rec.kilometer_after and rec.kilometer_after < rec.kilometer_before:
                raise ValidationError(_("Kilometer after must be greater than or equal to kilometer before."))

    @api.constrains("requester_employee_id", "project_name")
    def _check_project_name_matches_employee(self):
        for rec in self:
            employee = rec.requester_employee_id
            if not employee:
                continue
            expected_project = (employee.x_project_name or "").strip()
            entered_project = (rec.project_name or "").strip()
            if not expected_project:
                raise ValidationError(_("Requester employee does not have x_project_name set."))
            if expected_project != entered_project:
                raise ValidationError(_("Project must match requester employee x_project_name: %s") % expected_project)

    @api.constrains("requester_employee_id", "police_number_id")
    def _check_police_number_owner(self):
        for rec in self:
            if rec.police_number_id and rec.requester_employee_id and rec.police_number_id.employee_id != rec.requester_employee_id:
                raise ValidationError(_("Selected police number does not belong to the requester employee."))

    def _ensure_requester_context(self):
        for rec in self:
            if not rec.requester_employee_id:
                raise UserError(_("Requester employee is required."))
            if not rec.requester_employee_id.x_project_name:
                raise UserError(_("Requester employee must have x_project_name before creating OPEX request."))
            if not rec.police_number_id:
                raise UserError(_("Police number must be selected from master data."))
            if rec.police_number_id.employee_id != rec.requester_employee_id:
                raise UserError(_("Selected police number is not registered under this requester employee."))

    def _notify_admin_action_required(self, summary):
        recipients = (
            self.env.ref("aventis_e_opex.group_aventis_e_opex_admin").users
            | self.env.ref("aventis_e_opex.group_aventis_e_opex_l2").users
        )
        for rec in self:
            rec.message_post(
                body=summary,
                partner_ids=recipients.mapped("partner_id").ids,
            )

    def _notify_field_team_update(self, message):
        for rec in self:
            partner = rec.requester_user_id.partner_id
            rec.message_post(body=message, partner_ids=partner.ids)

    def _notify_state_change(self, old_state):
        self.ensure_one()
        if self.state in ("approved", "rejected", "settlement_returned", "completed"):
            self._notify_field_team_update(
                _("Aventis E-OPEX request %s changed from %s to %s.") % (
                    self.name,
                    dict(self._fields["state"].selection).get(old_state, old_state or "-"),
                    dict(self._fields["state"].selection).get(self.state, self.state),
                )
            )

    @api.model
    def get_menu_badges(self):
        user = self.env.user
        counts = {}
        if user.has_group("aventis_e_opex.group_aventis_e_opex_admin"):
            counts["aventis_e_opex.menu_aventis_e_opex_admin_root"] = self.search_count([
                ("state", "in", ["submitted", "settlement_submitted"]),
            ])
        if user.has_group("aventis_e_opex.group_aventis_e_opex_l2"):
            counts["aventis_e_opex.menu_aventis_e_opex_admin_root"] = counts.get(
                "aventis_e_opex.menu_aventis_e_opex_admin_root", 0
            ) + self.search_count([
                ("state", "=", "l1_approved"),
                ("request_type", "=", "special_request"),
            ])
        if user.has_group("aventis_e_opex.group_aventis_e_opex_field_team"):
            counts["aventis_e_opex.menu_aventis_e_opex_field_root"] = self.search_count([
                ("requester_user_id", "=", user.id),
                ("state", "in", ["approved", "rejected", "settlement_returned", "completed"]),
            ])
        return counts

    def action_submit_request(self):
        for rec in self:
            rec._ensure_requester_context()
            if not rec.activity or not rec.period or not rec.request_description:
                raise UserError(_("Activity, period, and request description are required."))
            rec.state = "submitted"
            rec._notify_admin_action_required(_("New Aventis E-OPEX request submitted: %s") % rec.name)
        return True

    def action_l1_approve(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError(_("Only submitted requests can be approved at L1."))
            vals = {
                "l1_approved_by": self.env.user.id,
                "l1_approved_date": fields.Datetime.now(),
            }
            vals["state"] = "l1_approved" if rec.request_type == "special_request" else "approved"
            rec.write(vals)
        return True

    def action_l2_approve(self):
        for rec in self:
            if rec.state != "l1_approved" or rec.request_type != "special_request":
                raise UserError(_("Only special requests in L1 Approved state can be approved at L2."))
            rec.write({
                "state": "approved",
                "l2_approved_by": self.env.user.id,
                "l2_approved_date": fields.Datetime.now(),
            })
        return True

    def action_reject(self):
        for rec in self:
            if rec.state not in ("submitted", "l1_approved", "settlement_submitted"):
                raise UserError(_("Only active approval requests can be rejected or returned."))
            new_state = "settlement_returned" if rec.state == "settlement_submitted" else "rejected"
            rec.write({
                "state": new_state,
                "reviewed_by": self.env.user.id,
                "reviewed_date": fields.Datetime.now(),
            })
        return True

    def action_submit_settlement(self):
        for rec in self:
            if rec.state not in ("approved", "settlement_returned"):
                raise UserError(_("Settlement can only be submitted after request approval or settlement return."))
            if not rec.settlement_line_ids:
                raise UserError(_("Please add at least one site / TT-WO settlement line."))
            if not rec.settlement_evidence_attachment_ids:
                raise UserError(_("Please upload at least one settlement evidence attachment."))
            if rec.kilometer_after < rec.kilometer_before:
                raise UserError(_("Kilometer after must be greater than or equal to kilometer before."))
            rec.settlement_line_ids._validate_before_submit()
            rec.write({
                "state": "settlement_submitted",
                "settlement_submitted_date": fields.Datetime.now(),
            })
            rec._notify_admin_action_required(_("Settlement submitted for Aventis E-OPEX request: %s") % rec.name)
        return True

    def action_admin_complete(self):
        for rec in self:
            if rec.state != "settlement_submitted":
                raise UserError(_("Only settlement submitted requests can be completed."))
            rec.write({
                "state": "completed",
                "reviewed_by": self.env.user.id,
                "reviewed_date": fields.Datetime.now(),
            })
        return True


class AventisOpexSettlementLine(models.Model):
    _name = "aventis.opex.settlement.line"
    _description = "Aventis E-OPEX Settlement Line"
    _order = "id desc"

    request_id = fields.Many2one("aventis.opex.request", required=True, ondelete="cascade")
    site_id = fields.Char(required=True)
    tt_wo = fields.Char(string="TT / WO", required=True)
    note = fields.Text()

    def _validate_before_submit(self):
        for rec in self:
            if not rec.site_id:
                raise UserError(_("Site ID is required on all settlement lines."))
            if not rec.tt_wo:
                raise UserError(_("TT / WO is required on all settlement lines."))
