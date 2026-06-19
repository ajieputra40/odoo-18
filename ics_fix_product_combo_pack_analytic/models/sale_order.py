from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = "sale.order"

    analytic_account_id = fields.Many2one(
        "account.analytic.account",
        string="Analytic Account",
        help="Placeholder to avoid crashes from third-party modules expecting this field."
    )
