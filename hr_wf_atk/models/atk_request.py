from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date
import logging

_logger = logging.getLogger(__name__)

class HrWfAtkRequest(models.Model):
    _name = "hr.wf.atk.request"
    _description = "ATK Request"
    _inherit = ["mail.thread", "mail.activity.mixin", "wf.super.admin.mixin"]
    _order = "create_date desc"

    def _wf_message_with_timestamp(self, message):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return _("<b>Date Time:</b> %s<br/>%s") % (local_dt.strftime("%Y-%m-%d %H:%M:%S"), message)

    name = fields.Char(default="/", readonly=True, copy=False, tracking=True)

    requester_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        readonly=True,
        tracking=True,
    )

    employee_id = fields.Many2one("hr.employee", tracking=True, default=lambda self: self.env.user.employee_id)



    # employee_id = fields.Many2one(
    #     "hr.employee",
    #     string="Employee",
    #     required=True,
    #     default=lambda self: self.env.user.employee_id,
    #     tracking=True,
    # )

    # employee_id = fields.Many2one("hr.employee", tracking=True)

    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)
    # l1_user_id = fields.Many2one("res.users", store=True)




    # =================================================
    # APPROVERS
    # =================================================


    ga_group_id = fields.Many2one(
        "res.groups",
        string="GA Group",
        default=lambda s: s.env.ref("hr_wf_reimbursement.group_ga", raise_if_not_found=False),
    )

    # =================================================
    # STATE
    # =================================================

    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("l1", "L1 Approved"),
        ("approved", "GA Approved"),
        ("released", "Released (Stock Issued)"),
        ("rejected", "Rejected"),
    ], default="draft", tracking=True)

    line_ids = fields.One2many(
        "hr.wf.atk.request.line",
        "request_id",
        string="ATK Items",
        tracking=True,
    )

    # =================================================
    # SEQUENCE
    # =================================================

    @api.model
    def create(self, vals):
        if vals.get("name", "/") == "/":
            vals["name"] = self.env["ir.sequence"].next_by_code("hr.wf.atk.request") or "/"
        rec = super().create(vals)
        # rec._subscribe_followers()
        return rec

    # def _subscribe_followers(self):
    #     for rec in self:
    #         partners = []
    #         if rec.requester_id.partner_id:
    #             partners.append(rec.requester_id.partner_id.id)
    #         if rec.l1_user_id and rec.l1_user_id.partner_id:
    #             partners.append(rec.l1_user_id.partner_id.id)
    #         rec.message_subscribe(partner_ids=partners)

    # =================================================
    # HELPERS
    # =================================================

    def _notify_user(self, user, summary):
        if not user:
            return
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary,
            note=_("Action required"),
            date_deadline=fields.Date.to_string(date.today()),
        )

    def _notify_ga_group(self, summary):
        group = self.env.ref("hr_wf_reimbursement.group_ga", raise_if_not_found=False)
        if group:
            for user in group.users:
                self._notify_user(user, summary)

    # =================================================
    # WORKFLOW ACTIONS
    # =================================================

    def action_submit(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_("Please add at least one ATK item."))

            for line in rec.line_ids:
                if line.quantity <= 0:
                    raise UserError(
                        _("Requested quantity must be greater than 0 for item %s.")
                        % line.atk_stock_id.name
                    )

                if line.atk_stock_id.qty_on_hand <= 0:
                    raise UserError(
                        _("ATK item %s is out of stock and cannot be submitted.")
                        % line.atk_stock_id.name
                    )

                if line.quantity > line.atk_stock_id.qty_on_hand:
                    raise UserError(
                        _("Not enough stock for %s. Available: %s")
                        % (line.atk_stock_id.name, line.atk_stock_id.qty_on_hand)
                    )

            if not rec.l1_user_id:
                raise UserError(_("This employee does not have a manager user set (L1)."))

            rec.state = "submitted"

    def action_l1_approve(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError(_("Only Submitted requests can be L1 approved."))

            if self.env.user != rec.l1_user_id:
                raise UserError(_("Only the assigned L1 Approver can approve this request."))

            rec.state = "l1"

            # # 🔔 Notify GA
            # rec._notify_ga_group(_("ATK Request Awaiting GA Approval"))

    def action_ga_approve(self):
        ga_group = self.env.ref("hr_wf_reimbursement.group_ga", raise_if_not_found=False)

        for rec in self:
            if rec.state != "l1":
                raise UserError(_("Only L1 approved requests can be GA approved."))

            if not ga_group or ga_group not in self.env.user.groups_id:
                raise UserError(_("Only GA members can approve ATK requests."))

            rec.state = "approved"

    def action_release_stock(self):
        ga_group = self.env.ref("hr_wf_reimbursement.group_ga", raise_if_not_found=False)

        for rec in self:
            if rec.state != "approved":
                raise UserError(_("Only GA approved requests can be released."))

            if not ga_group or ga_group not in self.env.user.groups_id:
                raise UserError(_("Only GA members can release ATK stock."))

            # 🔒 Validate & deduct stock per line
            for line in rec.line_ids:
                if line.quantity > line.atk_stock_id.qty_on_hand:
                    raise UserError(
                        _("Insufficient stock for %s. Available: %s") %
                        (line.atk_stock_id.name, line.atk_stock_id.qty_on_hand)
                    )

            # 📉 Deduct stock
            for line in rec.line_ids:
                line.atk_stock_id.qty_on_hand -= line.quantity

            rec.state = "released"

            rec.message_post(
                body=rec._wf_message_with_timestamp(
                    _("✅ ATK stock has been released and deducted from inventory.")
                )
            )

    def action_reject(self):
        for rec in self:
            if rec.state not in ("submitted", "l1", "approved"):
                raise UserError(_("Only active requests can be rejected."))

            rec.state = "rejected"

            # # 🔔 Notify requester
            # if rec.requester_id:
            #     rec._notify_user(rec.requester_id, _("Your ATK request has been rejected."))


    @api.depends("requester_id")
    def _compute_chain(self):
        for rec in self:
            emp = rec.requester_id.employee_id
            l1_emp = emp.parent_id
            l1_user = l1_emp.user_id if l1_emp else False

            rec.l1_user_id = l1_user.id if l1_user else False


    @api.constrains("line_ids")
    def _check_duplicate_items(self):
        for rec in self:
            items = rec.line_ids.mapped("atk_stock_id")
            if len(items) != len(set(items.ids)):
                raise UserError(_("You cannot request the same ATK item more than once."))
