from odoo import fields, models


class BerniagaTenantPackage(models.Model):
    _name = "berniaga.tenant.package"
    _description = "Berniaga Tenant Package"
    _order = "price_monthly, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    price_monthly = fields.Monetary(required=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    user_limit = fields.Integer(default=1)
    outlet_limit = fields.Integer(default=1)
    include_delivery = fields.Boolean()
    include_customer_portal = fields.Boolean()
    include_whatsapp_notification = fields.Boolean()
    active = fields.Boolean(default=True)
    notes = fields.Text()

