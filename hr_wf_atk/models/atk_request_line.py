from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class HrWfAtkRequestLine(models.Model):
    _name = "hr.wf.atk.request.line"
    _description = "ATK Request Line"

    request_id = fields.Many2one(
        "hr.wf.atk.request",
        required=True,
        ondelete="cascade",
    )

    atk_stock_id = fields.Many2one(
        "hr.wf.atk.stock",
        string="ATK Item",
        required=True,
        domain=[("qty_on_hand", ">", 0)],
    )

    available_qty = fields.Integer(
        related="atk_stock_id.qty_on_hand",
        string="Available Stock",
        readonly=True,
    )

    quantity = fields.Integer(
        string="Requested Qty",
        required=True,
    )

    note = fields.Char("Item Note")

    @api.constrains("atk_stock_id", "quantity")
    def _check_stock_selection(self):
        for rec in self:
            if rec.atk_stock_id and rec.atk_stock_id.qty_on_hand <= 0:
                raise ValidationError(
                    _("ATK item %s is out of stock and cannot be requested.") % rec.atk_stock_id.name
                )
            if rec.quantity <= 0:
                raise ValidationError(_("Requested quantity must be greater than zero."))
