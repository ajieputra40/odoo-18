# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for picking in self:
            if picking.state == 'done' and picking.picking_type_code == 'outgoing' and picking.sale_id:
                for move_line in picking.move_line_ids_without_package:
                    if move_line.product_id.product_tmpl_id.warranty_available:
                        # Create customer warranty
                        warranty_vals = {
                            'product_tmpl_id': move_line.product_id.product_tmpl_id.id,
                            'product_id': move_line.product_id.id,
                            'lot_id': move_line.lot_id.id,
                            'partner_id': picking.partner_id.id,
                            'sale_id': picking.sale_id.id,
                            'start_date': fields.Date.context_today(self),
                            'group_id': move_line.product_id.product_tmpl_id.warranty_group_id.id,
                        }
                        warranty = self.env['customer.warranty'].create(warranty_vals)
                        warranty.action_confirm()
        return res
