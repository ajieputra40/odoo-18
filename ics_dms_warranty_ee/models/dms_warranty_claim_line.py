# -*- coding: utf-8 -*-

from odoo import fields, models, _


class DMSWarrantyClaimLine(models.Model):
    _name = "dms.warranty.claim.line"
    _description = "DMS Warranty Claim Line"
    _order = "id desc"

    claim_request_id = fields.Many2one(
        "dms.warranty.claim",
        string="Claim Request",
        ondelete="cascade",
        required=True,
        readonly=True,
    )
    product_id = fields.Many2one(
        "product.product", string="Product", readonly=True)
    quantity = fields.Float(string="Quantity", readonly=True)
    price = fields.Monetary(
        string="Price", currency_field="currency_id", readonly=True)
    currency_id = fields.Many2one(
        "res.currency", string="Currency", readonly=True)
