import uuid
from datetime import timedelta

from odoo import _, api, fields, models


class BerniagaLaundryOrder(models.Model):
    _name = "berniaga.laundry.order"
    _description = "Berniaga Laundry Order"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "order_date desc, id desc"

    name = fields.Char(default="New", required=True, copy=False, tracking=True)
    partner_id = fields.Many2one("res.partner", tracking=True)
    phone = fields.Char(tracking=True)
    order_date = fields.Date(default=fields.Date.context_today, tracking=True)
    promised_date = fields.Date(tracking=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("received", "Received"),
            ("washing", "Washing"),
            ("drying", "Drying"),
            ("ironing", "Ironing"),
            ("qc", "QC"),
            ("ready", "Ready"),
            ("delivered", "Delivered"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        tracking=True,
    )
    line_ids = fields.One2many("berniaga.laundry.order.line", "order_id", string="Order Lines")
    total_weight = fields.Float(compute="_compute_amounts", store=True)
    total_amount = fields.Monetary(compute="_compute_amounts", store=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    payment_status = fields.Selection(
        [("unpaid", "Unpaid"), ("partial", "Partial"), ("paid", "Paid")],
        default="unpaid",
        tracking=True,
    )
    pickup_required = fields.Boolean()
    delivery_required = fields.Boolean()
    address = fields.Text()
    notes = fields.Text()
    user_id = fields.Many2one("res.users", default=lambda self: self.env.user, tracking=True)
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company, required=True)
    pos_order_id = fields.Many2one("pos.order", string="POS Order", copy=False)
    portal_access_token = fields.Char(default=lambda self: uuid.uuid4().hex, copy=False, index=True)
    tracking_code = fields.Char(default=lambda self: uuid.uuid4().hex[:10].upper(), copy=False, index=True)

    @api.depends("line_ids.subtotal", "line_ids.weight")
    def _compute_amounts(self):
        for order in self:
            order.total_amount = sum(order.line_ids.mapped("subtotal"))
            order.total_weight = sum(order.line_ids.mapped("weight"))

    @api.model
    def create(self, vals):
        if vals.get("name", "New") == "New":
            vals["name"] = self.env["ir.sequence"].next_by_code("berniaga.laundry.order") or "New"
        if not vals.get("promised_date") and vals.get("order_date"):
            vals["promised_date"] = fields.Date.from_string(vals["order_date"]) + timedelta(days=1)
        return super().create(vals)

    def _set_state(self, state):
        self.write({"state": state})
        self.message_post(body=_("Laundry order moved to %s.") % state)
        return True

    def action_receive_order(self):
        return self._set_state("received")

    def action_start_washing(self):
        return self._set_state("washing")

    def action_start_drying(self):
        return self._set_state("drying")

    def action_start_ironing(self):
        return self._set_state("ironing")

    def action_qc(self):
        return self._set_state("qc")

    def action_mark_ready(self):
        return self._set_state("ready")

    def action_mark_delivered(self):
        return self._set_state("delivered")

    def action_mark_done(self):
        return self._set_state("done")

    def action_cancel(self):
        return self._set_state("cancelled")

    def action_reset_to_draft(self):
        return self._set_state("draft")


class BerniagaLaundryOrderLine(models.Model):
    _name = "berniaga.laundry.order.line"
    _description = "Berniaga Laundry Order Line"
    _order = "id"

    order_id = fields.Many2one("berniaga.laundry.order", required=True, ondelete="cascade")
    service_id = fields.Many2one("berniaga.laundry.service", required=True)
    description = fields.Char()
    quantity = fields.Float(default=1.0)
    weight = fields.Float(default=0.0)
    price_unit = fields.Monetary(required=True)
    currency_id = fields.Many2one(related="order_id.currency_id", store=True, readonly=True)
    subtotal = fields.Monetary(compute="_compute_subtotal", store=True)
    item_notes = fields.Text()

    @api.depends("quantity", "price_unit")
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.price_unit

