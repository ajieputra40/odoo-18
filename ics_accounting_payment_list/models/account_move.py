from odoo import models, fields

class AccountMove(models.Model):
    _inherit = 'account.move'

    payment_list_ids = fields.One2many(
        'payment.list',
        'move_id',
        string='Payment List'
    )
