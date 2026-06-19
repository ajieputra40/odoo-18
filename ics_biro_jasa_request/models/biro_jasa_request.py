# -*- coding: utf-8 -*-

from odoo import api, fields, models, _

class BiroJasaRequest(models.Model):
    _name = 'biro.jasa.request'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'List of requested biro jasa'

    name = fields.Char(string='Biro Jasa Request No.')
    sale_order_id = fields.Many2one('sale.order', string="Sales Order")
    partner_id = fields.Many2one('res.partner', string="Customer Name", related='sale_order_id.partner_id')
    stnk_bpkb_name_id = fields.Many2one('res.partner',string="STNK/BPKB Name", related='sale_order_id.registration_id')
    stnk_bpkb_address = fields.Char(string='STNK/BPKB Address', related='sale_order_id.registration_id.street')
    model_id = fields.Many2one('product.template', string="Product", related='sale_order_id.model_id')
    color_id = fields.Many2one('product.attribute.value', string="Variant", related='sale_order_id.color_id')
    serial_number_id = fields.Many2one('stock.lot', string="Serial Number", related='sale_order_id.serial_number_id')
    skel_number = fields.Char(string="No. Rangka", related='sale_order_id.skel_number')
    engine_number = fields.Char(string="No. Mesin", related='sale_order_id.engine_number')
    production_year = fields.Char(string="Tahun Produksi", related='sale_order_id.production_year')
    user_id = fields.Many2one('res.users', string="Requested By", default=lambda self: self.env.uid)
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    purchase_request_id = fields.Many2one('purchase.request', string="PR No.")
    purchase_order_id = fields.Many2one('purchase.order', string="PO No.")
    create_date = fields.Date(string='Created On', default=fields.Date.today())
    vendor_id = fields.Many2one('res.partner', string="Vendor", related='purchase_order_id.partner_id')
    stnk_number_id = fields.Many2one('stock.lot', string="STNK No.")
    stnk_position_id = fields.Many2one('stock.location', string="STNK Position", related='stnk_number_id.location_id')
    state = fields.Selection([
        ('draft','Draft'),
        ('waiting_pr','Waiting PR'),
        ('pr','PR'),
        ('waiting_po','Waiting PO'),
        ('done','Done'),
        ('cancel','Canceled')], default='draft'
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name'):
                vals['name'] = 'New'
        res = super(BiroJasaRequest,self).create(vals_list)
        for record in res:
            record.sale_order_id.biro_jasa_request_id = record.id
        return res

    def action_submit(self):
        view_id = self.env.ref('purchase_request.view_purchase_request_form').id
        product = self.env['product.product'].search([('id','=',self.company_id.biro_jasa_product_template_id.id)])
        qty = len(self)
        vals_list = {
            'requested_by': self.env.uid,
            'line_ids': [(0, 0, {'product_id': product.id, 'product_qty': qty})],
        }
        purchase_request = self.env['purchase.request'].create(vals_list)
        for record in self:
            record.purchase_request_id = purchase_request.id

        if self.env.user.allowed_partner_group_ids[:1].type == 'purchase' or len(self.env.user.allowed_partner_group_ids) > 1:
            for rec in self:
                if rec.name == 'New':
                    rec.name = self.env['ir.sequence'].next_by_code(
                    'biro.jasa.request')
                else:
                    rec.name = rec.name
                rec.state = 'waiting_pr'

            return {
                    'name': 'Purchase Request',
                    'type': 'ir.actions.act_window',
                    'view_type': 'form',
                    'view_mode': 'form',
                    'res_model': 'purchase.request',
                    'res_id': purchase_request.id,
                    'view.id': view_id
                    }
        else:
            return True


    def action_cancel(self):
        return self.write({'state': 'cancel'})


    def action_draft(self):
        return self.write({'state': 'draft'})
