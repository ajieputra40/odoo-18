# -*- coding: utf-8 -*-

from odoo import fields, models, _


class DMSWarrantyClaim(models.Model):
    _name = "dms.warranty.claim"
    _description = "DMS Warranty Claim"
    _order = "create_date desc"

    name = fields.Char(string="Claim Request", readonly=True)
    warranty_id = fields.Many2one(
        "dms.warranty", string="Warranty", ondelete="cascade", required=True, readonly=True)
    partner_id = fields.Many2one(
        "res.partner", string="Customer", readonly=True)
    component_id = fields.Many2one(
        "warranty.component", string="Warranty Component", readonly=True)
    odometer_km = fields.Integer(string="Odometer (KM)", readonly=True)
    duration_months = fields.Integer(string="Duration (Months)", readonly=True)
    start_date = fields.Date(string="Start Date", readonly=True)
    end_date = fields.Date(string="End Date", readonly=True)
    group_id = fields.Many2one(
        "warranty.group", string="Warranty Group", readonly=True)
    product_tmpl_id = fields.Many2one(
        "product.template", string="Product", readonly=True)
    product_id = fields.Many2one(
        "product.product", string="Variant", readonly=True)
    lot_reference = fields.Char(
        string="Serial Number Reference", readonly=True)
    warranty_component_category = fields.Selection(
        related='component_id.category',
        store=True
    )
    line_ids = fields.One2many(
        "dms.warranty.claim.line",
        "claim_request_id",
        string="Claim Lines",
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company", string="Company", readonly=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("active", "Active"),
            ("in_progress", "In Progress"),
            ("claim", "Claim"),
            ("cancel", "Cancelled"),
            ("expired", "Expired"),
        ],
        default="draft",
        string="Status",
        readonly=True,
    )
    repair_id = fields.Many2one(
        "repair.order", string="Repair Order", readonly=True)
    x_external_reference = fields.Char(
        string="External Reference", readonly=True)
