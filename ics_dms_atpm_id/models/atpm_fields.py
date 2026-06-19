# -*- coding: utf-8 -*-
from odoo import models, fields, api

class AccountAccount(models.Model):
    _inherit = "account.account"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)

class AccountTax(models.Model):
    _inherit = "account.tax"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class AccountJournal(models.Model):
    _inherit = "account.journal"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ProductCategory(models.Model):
    _inherit = "product.category"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ProductAttribute(models.Model):
    _inherit = "product.attribute"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class UomCategory(models.Model):
    _inherit = "uom.category"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class UomUom(models.Model):
    _inherit = "uom.uom"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ProductTemplate(models.Model):
    _inherit = "product.template"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ProductProduct(models.Model):
    _inherit = "product.product"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class PartnerCategory(models.Model):
    _inherit = "res.partner.category"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class Partner(models.Model):
    _inherit = "res.partner"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

class ResCompany(models.Model):
    _inherit = "res.company"
    atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
    x_external_id = fields.Char(string="External ID (ATPM)", index=True)

    # x_atpm_company = fields.Char(string="ATPM Company", index=True)
    x_atpm_registered = fields.Boolean(
        string="ATPM Registered",
        compute="_compute_atpm_registered",
        store=True,
        index=True
    )

    x_atpm_company = fields.Many2one(
        "res.partner",
        string="ATPM Company",
        help="Linked partner record representing the ATPM company",
        index=True,
    )


    @api.depends("x_external_id")
    def _compute_atpm_registered(self):
        for rec in self:
            rec.x_atpm_registered = bool(rec.x_external_id)


# class PackProducts(models.Model):
#     _inherit = "pack.products"
#     atpm_id = fields.Integer("ATPM ID", index=True, readonly=True)
#     x_external_id = fields.Char(string="External ID (ATPM)", index=True)    