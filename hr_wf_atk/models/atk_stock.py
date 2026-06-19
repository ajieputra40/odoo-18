from odoo import models, fields

class HrWfAtkStock(models.Model):
    _name = "hr.wf.atk.stock"
    _description = "ATK Stock"

    name = fields.Char("Item Name", required=True)
    size = fields.Char("Size")
    type = fields.Char("Type")
    uom = fields.Char("Unit")
    qty_on_hand = fields.Integer("Stock Qty", default=0)
    note = fields.Text("Note")