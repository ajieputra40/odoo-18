# -*- coding: utf-8 -*-
from odoo import fields, models


class MppMasterMixin(models.AbstractModel):
    _name = "mpp.master.mixin"
    _description = "MPP Master Mixin"
    _order = "code, name, id"

    code = fields.Char(required=True, index=True)
    name = fields.Char(required=True, index=True)
    dimension_value_type = fields.Selection(
        [
            ("standard", "Standard"),
            ("heading", "Heading"),
            ("total", "Total"),
            ("begin_total", "Begin Total"),
            ("end_total", "End Total"),
        ],
        string="Dimension Value Type",
        default="standard",
        required=True,
        help="Used to classify the master data value for reporting and grouping purposes.",
    )
    totaling = fields.Char(
        string="Totaling",
        help="Optional totaling expression or grouping code used for reporting structure.",
    )
    blocked = fields.Boolean(
        string="Blocked",
        help="Blocked values cannot be used on new MPP project requests.",
    )
    active = fields.Boolean(default=True)
    description = fields.Text()

    _sql_constraints = [
        ("code_unique", "unique(code)", "Code must be unique."),
    ]


class MppBusinessUnit(models.Model):
    _name = "mpp.business.unit"
    _description = "MPP Business Unit"
    _inherit = "mpp.master.mixin"

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        help="Company that owns this business unit.",
    )
    manager_id = fields.Many2one(
        "hr.employee",
        string="Business Unit Manager",
        help="Responsible manager for this business unit.",
    )
    cost_center_code = fields.Char(
        string="Cost Center Code",
        help="Internal cost center code used by finance or controlling.",
    )


class MppCustomer(models.Model):
    _name = "mpp.customer"
    _description = "MPP Customer"
    _inherit = "mpp.master.mixin"

    partner_id = fields.Many2one(
        "res.partner",
        string="Related Customer",
        domain="[('is_company', '=', True)]",
        help="Optional link to the standard Odoo customer record.",
    )
    account_manager_id = fields.Many2one(
        "hr.employee",
        string="Account Manager",
        help="Internal PMT account manager responsible for this customer.",
    )
    email = fields.Char(
        string="Customer Email",
        help="Primary customer email used for coordination.",
    )
    phone = fields.Char(
        string="Customer Phone",
        help="Primary customer phone number.",
    )


class MppRegion(models.Model):
    _name = "mpp.region"
    _description = "MPP Region"
    _inherit = "mpp.master.mixin"

    country_id = fields.Many2one(
        "res.country",
        string="Country",
        help="Country for the region master.",
    )
    region_manager_id = fields.Many2one(
        "hr.employee",
        string="Region Manager",
        help="Person responsible for regional manpower coordination.",
    )
    coverage_area = fields.Char(
        string="Coverage Area",
        help="Free-text area description, for example Jabodetabek, Sumatra, or National.",
    )
