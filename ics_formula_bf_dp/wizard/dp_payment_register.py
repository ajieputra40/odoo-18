# -*- coding: utf-8 -*-

from odoo import models, fields, _
from odoo.exceptions import UserError


class DPPaymentRegister(models.Model):
    _inherit = 'dp.payment.register'

    def make_advance_payment(self):
        self.ensure_one()

        dp_sale_id = self.env.context.get("active_id")
        if not dp_sale_id:
            ids = self.env.context.get("active_ids") or []
            dp_sale_id = ids[0] if ids else False

        if dp_sale_id:
            dp_sale = self.env["so.downpayment"].browse(dp_sale_id)
            so = dp_sale.sale_order_id
            if so and dp_sale.payment_type != 'booking_fee':
                approved = self.env["leasing.request"].search_count([
                    ("sale_order_id", "=", so.id),
                    ("state", "in", ["approved", "done"]),
                ])
                if not approved:
                    raise UserError(_("Booking Fee or DP can't be processed until the leasing request is approved."))

        return super(DPPaymentRegister, self).make_advance_payment()

