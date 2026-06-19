from odoo import models, fields

class UomUom(models.Model):
    _inherit = "uom.uom"

    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True,
        help="External identifier for DMS integration (used for upsert)."
    )