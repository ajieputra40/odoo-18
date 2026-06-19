from odoo import models, fields

class ResPartner(models.Model):
    _inherit = "res.partner"

    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True,
        help="External identifier for DMS integration (used for upsert)."
    )
    dms_id = fields.Char("DMS Partner ID", readonly=True, copy=False, index=True)
    dealer_company_id = fields.Many2one("res.company", string="Dealer Company")