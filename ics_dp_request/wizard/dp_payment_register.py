# -*- coding: utf-8 -*-

from odoo import _, api, exceptions, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class DPPaymentRegister(models.Model):
    _name = 'dp.payment.register'
    _description = "DP Payment Register"

    order_id = fields.Many2one("sale.order", required=True)
    journal_id = fields.Many2one(
        "account.journal",
        "Journal",
        required=True,
        domain=[("type", "in", ("bank", "cash"))],
    )
    destination_account_id = fields.Many2one(
        'account.account',
        'Account'
    )
    journal_currency_id = fields.Many2one(
        "res.currency",
        "Journal Currency",
        store=True,
        readonly=False,
        compute="_compute_get_journal_currency",
    )
    currency_id = fields.Many2one("res.currency", "Currency", readonly=True)
    amount_total = fields.Monetary(
        string="Amount",
        readonly=True
    )
    date = fields.Date(required=True, default=fields.Date.context_today)
    currency_amount = fields.Monetary(
        "Curr. amount", readonly=True, currency_field="currency_id"
    )
    memo = fields.Char("Memo")
    payment_type = fields.Selection(
        [("inbound", "Inbound"), ("outbound", "Outbound")],
        default="inbound",
        required=True,
    )

    @api.depends("journal_id")
    def _compute_get_journal_currency(self):
        for wzd in self:
            wzd.journal_currency_id = (
                wzd.journal_id.currency_id.id
                or wzd.journal_id.company_id.currency_id.id
            )

    @api.constrains("amount_total")
    def check_amount(self):
        if self.amount_total <= 0:
            raise exceptions.ValidationError(
                _("Amount of advance must be positive."))
        if self.env.context.get("active_id", False):
            self.onchange_date()
            if (
                float_compare(
                    self.currency_amount,
                    self.order_id.amount_total,
                    precision_digits=2,
                )
                > 0
            ):
                raise exceptions.ValidationError(
                    _("Amount of advance is greater than amount to invoice")
                )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        dp_sale_ids = self.env.context.get("active_ids", [])
        if not dp_sale_ids:
            return res
        dp_sale_id = fields.first(dp_sale_ids)
        dp_sale = self.env["so.downpayment"].browse(dp_sale_id)
        if "amount_total" in fields_list:
            res.update(
                {
                    "order_id": dp_sale.sale_order_id.id,
                    "amount_total": dp_sale.amount,
                    "currency_id": dp_sale.currency_id.id,
                    "journal_id": dp_sale.journal_id.id,
                    "memo": dp_sale.sale_order_id.name or dp_sale.name,
                    "destination_account_id": dp_sale.company_id.dp_account_id.id if dp_sale.company_id.dp_account_id else False
                }
            )

        return res

    @api.onchange("journal_id", "date", "amount_total")
    def onchange_date(self):
        if self.journal_currency_id != self.currency_id:
            amount_total = self.journal_currency_id._convert(
                self.amount_total,
                self.currency_id,
                self.order_id.company_id,
                self.date or fields.Date.today(),
            )
        else:
            amount_total = self.amount_total
        self.currency_amount = amount_total

    def _prepare_payment_vals(self, dp_sale):
        partner_id = dp_sale.partner_id.commercial_partner_id.id
        if self.amount_total < 0.0:
            raise UserError(
                _(
                    "The amount to advance must always be positive. "
                    "Please use the payment type to indicate if this "
                    "is an inbound or an outbound payment."
                )
            )

        return {
            "date": self.date,
            "amount": self.amount_total,
            "payment_type": self.payment_type,
            "partner_type": "customer",
            "memo": self.memo,
            "journal_id": self.journal_id.id,
            "currency_id": self.journal_currency_id.id,
            "partner_id": partner_id,
            "dp_sale_id": dp_sale.id,
            "payment_method_id": self.env.ref(
                "account.account_payment_method_manual_in"
            ).id,
        }

    def make_advance_payment(self):
        """Create customer paylines and validates the payment"""
        self.ensure_one()
        payment_obj = self.env["account.payment"]
        dp_sale_obj = self.env["so.downpayment"]
        dp_sale_ids = self.env.context.get("active_ids", [])
        if dp_sale_ids:
            dp_sale_id = fields.first(dp_sale_ids)
            dp_sale = dp_sale_obj.browse(dp_sale_id)
            payment_vals = self._prepare_payment_vals(dp_sale)
            payment = payment_obj.create(payment_vals)
            dp_sale.account_payment_ids |= payment
            dp_sale.state = 'done'
            payment.action_post()

        return {
            "type": "ir.actions.act_window_close",
        }
