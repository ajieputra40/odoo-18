from odoo import fields, models


class BerniagaPosPaymentNote(models.Model):
    _name = "berniaga.pos.payment.note"
    _description = "Berniaga POS Payment Note"
    _order = "name"

    name = fields.Char(required=True)
    description = fields.Text(required=True)
    active = fields.Boolean(default=True)

