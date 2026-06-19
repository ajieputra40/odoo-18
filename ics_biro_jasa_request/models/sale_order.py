# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'


    biro_jasa_request_id = fields.Many2one('biro.jasa.request', string='Biro Jasa Request No.')
    biro_jasa_vendor_id = fields.Many2one('res.partner', related='biro_jasa_request_id.vendor_id', string='Biro Jasa Vendor')
    biro_jasa_status = fields.Selection([
        ('draft','Draft'),
        ('waiting_pr','Waiting PR'),
        ('pr','PR'),
        ('waiting_po','Waiting PO'),
        ('done','Done'),
        ('cancel','Canceled')], string='Biro Jasa Status', related='biro_jasa_request_id.state'
    )
    count_biro_jasa = fields.Integer(
        compute="_compute_biro_jasa")

    @api.depends('biro_jasa_request_id')
    def _compute_biro_jasa(self):
        for order in self:
            order.count_biro_jasa = 0
            if order.biro_jasa_request_id:
                order.count_biro_jasa = len(order.biro_jasa_request_id)

    def action_confirm(self):
        res = super().action_confirm()

        if 'spk' in self.order_line.mapped('product_id.commercial_category'):
            vals_list = {
                'sale_order_id': self.id,
                'partner_id': self.partner_id.id,
                'stnk_bpkb_name_id': self.registration_id.id,
                'stnk_bpkb_address': self.registration_id.street,
                'model_id': self.model_id.id,
                'color_id': self.color_id.id,
                'serial_number_id': self.serial_number_id.id,
                'skel_number': self.skel_number,
                'engine_number': self.engine_number,
                'production_year': self.production_year
            }
            self.env['biro.jasa.request'].sudo().create(vals_list)
            purchase_group = 'ics_partner_group.group_partner_group_type_purchase'
            datas = self.env['res.users'].search([('company_id','=',self.env.user.company_id.id)])
            purchases = []
            for user in datas:
                if user.has_group(purchase_group):
                    purchases.append(user.login)
            for purchasing in purchases:
                email_context = {
                    'email_to': purchasing
                }
                self.env.ref('ics_biro_jasa_request.new_biro_jasa_request_mail_template').send_mail(self.biro_jasa_request_id.id,
                                                                                            email_values=email_context,
                                                                                            force_send=True)
            return res
        else:
            return res


    def action_open_biro_jasa(self):
        view_id = self.env.ref('ics_biro_jasa_request.ics_biro_jasa_request_form').id
        bjr = self.env['biro.jasa.request'].search([('sale_order_id','=',self.id)])
        return {
                'name': 'Biro Jasa',
                'type': 'ir.actions.act_window',
                'res_model': 'biro.jasa.request',
                'res_id': bjr.id,
                'view_mode': 'form',
                'view_id': view_id,
            }