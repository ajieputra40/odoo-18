from odoo import models, fields, api
from odoo.tools import float_is_zero

class SaleOrder(models.Model):
    _inherit = "sale.order"

    x_atpm_registered = fields.Boolean(string="ATPM Registered", readonly=True)
    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True,
        help="External identifier for DMS integration (used for upsert)."
    )

    atpm_warranty = fields.Boolean(
        string="ATPM Warranty",
        help="If enabled, all order lines will have a 100% discount."
    )

    # NEW: warranty lines for the Lot/Serial tab
    warranty_line_ids = fields.One2many(
        'sale.order.warranty.line',
        'order_id',
        string='Warranty Lots',
        copy=False,
    )

    dms_id = fields.Char(string="DMS ID")
    dms_po = fields.Char(string="Purchase Order")

    # === UI ONCHANGE ===
    @api.onchange('atpm_warranty')
    def _onchange_atpm_warranty_set_discounts(self):
        for order in self:
            # discount all lines
            for line in order.order_line:
                if line.product_id:
                    line.discount = 100.0 if order.atpm_warranty else 0.0
            # mirror warranty lines
            if order.atpm_warranty:
                order._sync_warranty_lines_from_so_lines()
            else:
                order.warranty_line_ids = [(5, 0, 0)]

    # === SERVER-SIDE ENFORCEMENT ===
    def write(self, vals):
        res = super().write(vals)
        if 'atpm_warranty' in vals:
            for order in self:
                for line in order.order_line:
                    if line.product_id:
                        line.discount = 100.0 if order.atpm_warranty else 0.0

                if order.atpm_warranty:
                    order._sync_warranty_lines_from_so_lines()
                else:
                    order.warranty_line_ids.unlink()
        # resync if lines were changed in batch x2many commands
        if 'order_line' in vals:
            for order in self.filtered('atpm_warranty'):
                order._sync_warranty_lines_from_so_lines()
        return res

    # === LOT SOURCE HELPER: find a unique incoming lot for a product (fallback if no explicit SO→PO link) ===
    def _get_unique_recent_incoming_lot(self, product):
        """Return a lot if exactly one lot has been received for 'product' in this company; else False."""
        self.ensure_one()
        if not product:
            return False
        mls = self.env['stock.move.line'].sudo().search([
            ('product_id', '=', product.id),
            ('picking_id.picking_type_id.code', '=', 'incoming'),
            '|', ('picking_id.company_id', '=', False), ('picking_id.company_id', '=', self.company_id.id),
            ('lot_id', '!=', False),
        ], order='create_date desc', limit=50)
        lots = mls.mapped('lot_id')
        uniq = set(lots.ids)
        return lots[0] if len(uniq) == 1 else False

    # === MIRROR WARRANTY LINES FROM SO LINES ===
    def _sync_warranty_lines_from_so_lines(self):
        for order in self:
            if not order.id:
                continue
            if not order.atpm_warranty:
                continue
            wl_by_sol = {wl.sale_line_id.id: wl for wl in order.warranty_line_ids}
            for sol in order.order_line:
                if not sol.product_id:
                    continue
                
                wl = wl_by_sol.get(sol.id)
                if wl:
                    vals = {}
                    if wl.product_id != sol.product_id:
                        vals['product_id'] = sol.product_id.id
                    if wl.product_uom != sol.product_uom:
                        vals['product_uom'] = sol.product_uom.id
                    if float_is_zero(wl.quantity - sol.product_uom_qty,
                                     precision_rounding=(sol.product_uom.rounding or 0.0001)) is False:
                        vals['quantity'] = sol.product_uom_qty
                    # try auto-fill lot if uniquely determined
                    unique_lot = order._get_unique_recent_incoming_lot(sol.product_id)
                    if unique_lot and wl.lot_id != unique_lot:
                        vals['lot_id'] = unique_lot.id
                    if vals:
                        wl.write(vals)
                else:
                    vals = {
                        'order_id': order.id,
                        'sale_line_id': sol.id,
                        'product_id': sol.product_id.id,
                        'product_uom': sol.product_uom.id,
                        'quantity': sol.product_uom_qty,
                    }
                    unique_lot = order._get_unique_recent_incoming_lot(sol.product_id)
                    if unique_lot:
                        vals['lot_id'] = unique_lot.id
                    self.env['sale.order.warranty.line'].create(vals)
            # remove mirrors for deleted lines
            valid_sol_ids = set(order.order_line.ids)
            order.warranty_line_ids.filtered(lambda r: r.sale_line_id.id not in valid_sol_ids).unlink()


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.onchange('product_id', 'product_uom_qty', 'price_unit')
    def _onchange_default_discount_from_order(self):
        for line in self:
            order = line.order_id
            if order and order.atpm_warranty and line.product_id:
                line.discount = 100.0

    @api.model
    def create(self, vals):
        line = super().create(vals)
        order = line.order_id
        if order and order.atpm_warranty:
            if line.product_id and line.discount != 100.0:
                line.discount = 100.0
            order._sync_warranty_lines_from_so_lines()
        return line

    def write(self, vals):
        res = super().write(vals)
        if {'product_id', 'product_uom_qty', 'product_uom', 'price_unit', 'name'} & set(vals.keys()):
            for line in self:
                if line.order_id.atpm_warranty:
                    if line.product_id and line.discount != 100.0:
                        line.discount = 100.0
                    line.order_id._sync_warranty_lines_from_so_lines()
        return res

    def unlink(self):
        orders = self.mapped('order_id')
        res = super().unlink()
        for order in orders.filtered('atpm_warranty'):
            order._sync_warranty_lines_from_so_lines()
        return res


# NEW: warranty line model for SO
class SaleOrderWarrantyLine(models.Model):
    _name = 'sale.order.warranty.line'
    _description = 'Sale Order Warranty Lot Line'
    _order = 'id desc'

    order_id = fields.Many2one('sale.order', string='Sale Order',
                               ondelete='cascade', index=True, required=True)
    sale_line_id = fields.Many2one('sale.order.line', string='Sale Line',
                                   ondelete='cascade', index=True, required=True)

    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Quantity', required=True)
    product_uom = fields.Many2one('uom.uom', string='UoM', required=True)
    lot_id = fields.Many2one(
        'stock.lot',
        string='Lot/Serial Number',
        # domain is set in the XML using parent.company_id to avoid JS InvalidDomainError
    )

    _sql_constraints = [
        ('uniq_order_sol', 'unique(order_id, sale_line_id)',
         'A warranty line already exists for this Sales Order line.'),
    ]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for line in self:
            if line.product_id:
                line.product_uom = line.product_id.uom_id

    @api.onchange('sale_line_id')
    def _onchange_sale_line_id(self):
        for wl in self:
            sol = wl.sale_line_id
            if not sol:
                continue
            wl.order_id = sol.order_id
            wl.product_id = sol.product_id
            wl.product_uom = sol.product_uom
            wl.quantity = sol.product_uom_qty