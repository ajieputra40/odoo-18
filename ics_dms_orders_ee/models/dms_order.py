# -*- coding: utf-8 -*-
from odoo import api, fields, models

class DMSOrder(models.Model):
    _name = "dms.order"
    _description = "DMS Orders (from DMS Sales)"
    _order = "create_date desc"

    partner_id = fields.Many2one("res.partner", string="Customer")
    dealer_company_id = fields.Many2one("dms.dealer.company", string="Dealer Company")
    parent_id = fields.Many2one("dms.dealer.company", string="Parent Company")
    country_id = fields.Many2one("res.country", string="Country")

    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True,
        help="External identifier for DMS integration (used for upsert)."
    )
    dms_id = fields.Char(string="DMS ID", index=True)
    dms_so = fields.Char(string="DMS SO")

    leasing_account_id = fields.Many2one("res.partner", string="Leasing Account")

    order_date = fields.Datetime(string="Order Date")
    order_type = fields.Selection(
        string='Order Type',
        selection=[
            ('spk', 'SPK'),
            ('repairs', 'Repairs'),
            ('sales_order', 'Sales Order'),
        ],
        readonly=True
    )
    sales_type = fields.Selection(
        string='Sales Type',
        selection=[
            ('credit', 'Credit'),
            ('cash', 'Cash')
        ],
        readonly=True
    )
    leasing_account = fields.Char(string="Leasing Account", readonly=True)
    leasing_status = fields.Char(string="Leasing Status", readonly=True)

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id.id,
        required=True
    )
    amount_untaxed = fields.Monetary(
        string="Untaxed Amount", currency_field="currency_id",
        compute="_compute_amounts", store=True
    )
    amount_tax = fields.Monetary(
        string="Taxes", currency_field="currency_id",
        compute="_compute_amounts", store=True
    )
    amount_total = fields.Monetary(
        string="Total", currency_field="currency_id",
        compute="_compute_amounts", store=True
    )

    line_ids = fields.One2many("dms.order.line", "order_id", string="Order Lines")
    invoice_ids = fields.One2many("dms.order.invoice", "order_id", string="Invoices & Payments")
    lot_ids = fields.One2many("dms.order.lot", "order_id", string="Lots/Serials")

    request_payload = fields.Text()
    response_payload = fields.Text()
    status = fields.Char()
    error = fields.Text()
    repair_order = fields.Char("Repair Order")

    _sql_constraints = [
        ("dms_id_unique", "unique(dms_id)", "DMS ID must be unique.")
    ]

    @api.depends("line_ids.amount_subtotal", "line_ids.tax_amount")
    def _compute_amounts(self):
        for rec in self:
            untaxed = sum(rec.line_ids.mapped("amount_subtotal"))
            taxes = sum(rec.line_ids.mapped("tax_amount"))
            rec.amount_untaxed = untaxed
            rec.amount_tax = taxes
            rec.amount_total = untaxed + taxes


class DMSOrderLine(models.Model):
    _name = "dms.order.line"
    _description = "DMS Order Line"
    _order = "id"

    order_id = fields.Many2one("dms.order", required=True, ondelete="cascade")
    product_id = fields.Many2one("product.product", string="Product")
    category = fields.Char(string="Category")
    quantity = fields.Float(
        string="Quantity", digits="Product Unit of Measure", default=1.0
    )
    uom_id = fields.Many2one("uom.uom", string="UoM")
    price_unit = fields.Monetary(string="Unit Price", currency_field="currency_id")
    discount = fields.Float(string="Disc.%")
    tax_ids = fields.Many2many("account.tax", string="Taxes")
    tax_amount = fields.Monetary(string="Tax Amount", currency_field="currency_id", default=0.0)
    amount_subtotal = fields.Monetary(
        string="Amount", currency_field="currency_id",
        compute="_compute_amounts", store=True
    )
    amount_total = fields.Monetary(
        string="Total", currency_field="currency_id",
        compute="_compute_amounts", store=True
    )
    currency_id = fields.Many2one(related="order_id.currency_id", store=True, readonly=True)
    discount_fixed = fields.Float(
        string="Discount (Fixed)",
        digits="Product Price",
        help="Fixed amount discount.",
    )
    category_upper = fields.Char(string="Category", compute="_compute_category_upper", store=False)


    @api.depends("category")
    def _compute_category_upper(self):
        for rec in self:
            val = (rec.category or "").replace("_", " ").strip()
            rec.category_upper = val.title()

    @api.depends("quantity", "price_unit", "discount")
    def _compute_amounts(self):
        for line in self:
            price = (line.price_unit or 0.0) * (1.0 - (line.discount or 0.0) / 100.0)
            subtotal = (line.quantity or 0.0) * price
            line.amount_subtotal = subtotal
            line.amount_total = subtotal + (line.tax_amount or 0.0)


class DMSOrderInvoice(models.Model):
    _name = "dms.order.invoice"
    _description = "DMS Order - Invoice/Payment Detail"
    _order = "date desc"

    order_id = fields.Many2one("dms.order", required=True, ondelete="cascade")
    date = fields.Date(string="Date", readonly=True)
    invoice_type = fields.Char(string="Invoice Type", readonly=True)
    journal_entry = fields.Char(string="Journal Entry", readonly=True)
    amount = fields.Monetary(string="Amount", currency_field="currency_id", readonly=True)
    payment_status = fields.Selection(
        [("post", "Post"), ("paid", "Paid")],
        string="Payment Status", readonly=True
    )
    currency_id = fields.Many2one(related="order_id.currency_id", store=True, readonly=True)


class DMSOrderLot(models.Model):
    _name = "dms.order.lot"
    _description = "DMS Order - Lot/Serial"
    _order = "id"

    order_id = fields.Integer(string="Order Reference")
    order = fields.Char(string="Order Reference")
    product_id = fields.Integer(string="Product")
    product = fields.Char(string="Product")
    quantity = fields.Char(string="Quantity")
    uom_id = fields.Integer(string="UoM")
    uom = fields.Char(string="UoM")
    lot = fields.Char(string="Lot/Serial Number")
    dinamo_number = fields.Char(string="Dinamo Number")


class ResPartner(models.Model):
    _inherit = "res.partner"

    dealer_company_id = fields.Many2one('dms.dealer.company', string='Dealer Company')
