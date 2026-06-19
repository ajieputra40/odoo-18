# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    order_type = fields.Selection(
        selection_add=[('repairs', 'Repairs')],
    )

    @api.depends(
        'order_line',
        'order_line.product_id',
        'order_line.product_id.commercial_category',
        'repair_order_ids',
        'repair_order_ids.warranty_claim_request_ids',
    )
    def _compute_order_type(self):
        super()._compute_order_type()
        for order in self:
            if order.repair_order_ids:
                order.order_type = 'repairs'
