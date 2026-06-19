from odoo import _, fields, models


class PosOrder(models.Model):
    _inherit = "pos.order"

    laundry_order_id = fields.Many2one("berniaga.laundry.order", string="Laundry Order", copy=False)

    def action_create_laundry_order(self):
        self.ensure_one()
        if self.laundry_order_id:
            return self.laundry_order_id.get_formview_action()

        order = self.env["berniaga.laundry.order"].create(
            {
                "partner_id": self.partner_id.id,
                "phone": self.partner_id.mobile or self.partner_id.phone,
                "order_date": fields.Date.context_today(self),
                "promised_date": fields.Date.context_today(self),
                "notes": _("Created from POS order %s") % self.name,
                "pos_order_id": self.id,
            }
        )
        self.laundry_order_id = order.id
        # TODO: Add a POS frontend button and flow that creates the laundry order during checkout.
        return order.get_formview_action()

