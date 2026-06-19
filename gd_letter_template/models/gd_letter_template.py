# -*- coding: utf-8 -*-
from odoo import models, fields

class GreatDayLetterTemplate(models.Model):
    _name = "gd.letter.template"
    _description = "GreatDayHR Letter Template Registry"
    _rec_name = "name"
    _order = "code_type, name"

    name = fields.Char("Template Name", required=True)

    code_type = fields.Selection([
        ("warning_letter", "Warning Letter / SP"),
        ("addendum", "Addendum"),
        ("promotion", "Promotion"),
        ("termination", "Termination / Resignation"),
        ("contract_extension", "Contract Extension"),
        ("mutation", "Mutation"),
        ("reward", "Reward"),
        ("other", "Other"),
    ], string="Document Type", required=True)

    template_code = fields.Char(
        string="GreatDay Template Code",
        required=True,
        help="This is the template code from GreatDayHR"
    )

    description = fields.Text("Description")

    active = fields.Boolean(default=True)