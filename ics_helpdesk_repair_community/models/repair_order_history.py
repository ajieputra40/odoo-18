# -*- coding: utf-8 -*-

from odoo import fields, models, tools


class RepairOrderHistory(models.Model):
    _name = 'repair.order.history'
    _auto = False
    _description = 'Repair Order History'

    name = fields.Char(string='Repair Reference', readonly=True)
    schedule_date = fields.Datetime(string='Scheduled Date', readonly=True)
    start_repair_date = fields.Datetime(string='Start Repair Date', readonly=True)
    end_repair_date = fields.Datetime(string='End Repair Date', readonly=True)
    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    product_qty = fields.Float(string='Product Quantity', readonly=True)
    product_uom = fields.Many2one('uom.uom', string='Product Unit of Measure', readonly=True)
    user_id = fields.Many2one('res.users', string='Responsible', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Customer', readonly=True)
    picking_id = fields.Many2one('stock.picking', string='Picking', readonly=True)
    sale_order_id = fields.Many2one('sale.order', string='Sale Order', readonly=True)
    location_id = fields.Many2one('stock.location', string='Location', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)
    state = fields.Selection([
        ('draft', 'Quotation'),
        ('confirmed', 'Confirmed'),
        ('ready', 'Ready to Repair'),
        ('under_repair', 'Under Repair'),
        ('done', 'Repaired'),
        ('cancel', 'Cancelled'),
    ], string='State', readonly=True)
    lot_id = fields.Many2one('stock.lot', string='Lot/Serial', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, 'repair_order_history')
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW repair_order_history AS (
                SELECT
                    r.id,
                    r.name,
                    r.schedule_date,
                    r.start_repair_date,
                    r.end_repair_date,
                    r.product_id,
                    r.product_qty,
                    r.product_uom,
                    r.user_id,
                    r.partner_id,
                    r.picking_id,
                    r.sale_order_id,
                    r.location_id,
                    r.company_id,
                    r.state,
                    r.lot_id
                FROM
                    repair_order r
            )
        """)
