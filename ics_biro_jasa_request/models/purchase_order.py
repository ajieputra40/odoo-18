# Copyright 2018-2019 ForgeFlow, S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from markupsafe import Markup

from odoo import _, api, exceptions, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"



    def button_confirm(self):
        res = super().button_confirm()
        biro_jasa_ids = self.env['biro.jasa.request'].search([('purchase_order_id','=',self.id)])
        for record in biro_jasa_ids:
            record.state = 'done'
            email_context = {
                'email_to': record.sale_order_id.user_id.login
            }
            self.env.ref('ics_biro_jasa_request.done_biro_jasa_request_mail_template').send_mail(
                record.id,
                email_values=email_context,
                force_send=True)
        return res
