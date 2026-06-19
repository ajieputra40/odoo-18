from odoo import fields, models


class BerniagaLaundryService(models.Model):
    _name = "berniaga.laundry.service"
    _description = "Berniaga Laundry Service"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    service_type = fields.Selection(
        [("kiloan", "Kiloan"), ("satuan", "Satuan")],
        default="kiloan",
        required=True,
    )
    price = fields.Monetary(required=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    estimated_hours = fields.Float(default=24.0)
    active = fields.Boolean(default=True)
    notes = fields.Text()

