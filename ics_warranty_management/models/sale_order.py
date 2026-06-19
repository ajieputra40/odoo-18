# -*- coding: utf-8 -*-

from odoo import models, _, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    warranty_count = fields.Integer(
        string='Warranty Count',
        compute='_compute_warranty_count',
    )
    warranty_ids = fields.One2many(
        'customer.warranty',
        'sale_id',
        string='Warranties'
    )
    warranty_claim_ids = fields.Many2many(
        'warranty.claim.request',
        string='Warranty Claims',
        compute='_compute_warranty_claim_ids',
        readonly=True,
    )

    @api.depends('warranty_ids')
    def _compute_warranty_count(self):
        for order in self:
            order.warranty_count = len(order.warranty_ids.ids)

    @api.depends('repair_order_ids', 'repair_order_ids.warranty_claim_request_ids')
    def _compute_warranty_claim_ids(self):
        for order in self:
            claims = order.repair_order_ids.mapped('warranty_claim_request_ids')
            order.warranty_claim_ids = [(6, 0, claims.ids)] if claims else False

    def action_view_customer_warranty(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Customer Warranty'),
            'res_model': 'customer.warranty',
            'view_mode': 'list,form',
            'domain': [('sale_id', '=', self.id)],
            'context': {
                'default_sale_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }

    def _prepare_invoice(self):
        res = super()._prepare_invoice()
        repair_warranty = self.repair_order_ids.filtered('warranty_claim_request_ids')
        if repair_warranty:
            amount = sum(repair_warranty.mapped('warranty_claim_request_ids.component_id.warranty_cost'))
            res.update({
                'is_under_warranty': True,
                'warranty_amount': amount
            })
        return res

    def _create_invoices(self, grouped=False, final=False, date=None):
        invoices = super(SaleOrder, self)._create_invoices(
            grouped=grouped, final=final, date=date)

        repair_warranty = self.repair_order_ids.mapped('warranty_claim_request_ids')

        if repair_warranty:
            repair_warranty.write({
                'warranty_invoice_id': invoices[:1].id if invoices else False
            })

        return invoices