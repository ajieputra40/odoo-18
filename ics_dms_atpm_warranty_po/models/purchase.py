# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.tools import float_is_zero
from odoo.exceptions import UserError

class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    atpm_warranty = fields.Boolean(
        string="ATPM Warranty",
        help="If enabled, all order lines are discounted 100%% (free).",
    )

    warranty_line_ids = fields.One2many(
        'purchase.order.warranty.line',
        'order_id',
        string='Warranty Lots',
        copy=False
    )

    @api.onchange('order_line')
    def _onchange_order_line_sync_warranty(self):
        for order in self:
            if order.atpm_warranty:
                order._sync_warranty_lines_from_po_lines()

    @api.onchange('atpm_warranty')
    def _onchange_atpm_warranty(self):
        for order in self:
            if order.atpm_warranty:
                order._sync_warranty_lines_from_po_lines()

                for line in order.order_line:
                    if line.product_id:
                        line.discount = 100.0

                missing_lot_products = []
                for wl in order.warranty_line_ids:
                    if not wl.lot_id:
                        missing_lot_products.append(wl.product_id.display_name)

                if missing_lot_products:
                    return {
                        'warning': {
                            'title': _("Warranty Lot Required"),
                            'message': _(
                                "Please fill Lot/Serial Number for:\n- %s"
                            ) % "\n- ".join(missing_lot_products),
                        }
                    }

            else:
                order.warranty_line_ids = [(5, 0, 0)]
                for line in order.order_line:
                    if line.product_id:
                        line.discount = 0.0

    def _get_unique_incoming_lot_for_pol(self, pol):
        """Return a single lot if exactly one lot is used across incoming move lines for the given POL; otherwise False."""
        if not pol:
            return False
        mls = pol.move_ids.move_line_ids.filtered(
            lambda ml: ml.picking_id
            and ml.picking_id.picking_type_id.code == 'incoming'
            and ml.lot_id
        )
        lots = mls.mapped('lot_id')
        lots = lots.filtered(lambda l: l) 
        if len(lots) == 1:
            return lots[0]
        return False

    def _sync_warranty_lines_from_po_lines(self):
        """Ensure warranty_line_ids mirrors order_line (1:1 by purchase_line_id) and try autofill lot if uniquely determined."""
        for order in self:
            if not order.id:
                continue
            if not order.atpm_warranty:
                continue

            wl_by_pol = {wl.purchase_line_id.id: wl for wl in order.warranty_line_ids}

            for pol in order.order_line:
                wl = wl_by_pol.get(pol.id)
                if wl:
                    vals = {}
                    if wl.product_id != pol.product_id:
                        vals['product_id'] = pol.product_id.id
                    if wl.product_uom != pol.product_uom:
                        vals['product_uom'] = pol.product_uom.id
                    if float_is_zero(wl.quantity - pol.product_qty,
                                     precision_rounding=(pol.product_uom.rounding or 0.0001)) is False:
                        vals['quantity'] = pol.product_qty
                    unique_lot = self._get_unique_incoming_lot_for_pol(pol)

                    if unique_lot and not wl.lot_id:
                        vals['lot_id'] = unique_lot.id
                    if vals:
                        wl.write(vals)
                else:
                    vals = {
                        'order_id': order.id,
                        'purchase_line_id': pol.id,
                        'product_id': pol.product_id.id,
                        'product_uom': pol.product_uom.id,
                        'quantity': pol.product_qty,
                    }
                    unique_lot = self._get_unique_incoming_lot_for_pol(pol)
                    if unique_lot:
                        vals['lot_id'] = unique_lot.id
                    if pol.id:
                        self.env['purchase.order.warranty.line'].create(vals)

            valid_pol_ids = set(order.order_line.ids)
            (order.warranty_line_ids.filtered(
                lambda r: not r.purchase_line_id or r.purchase_line_id.id not in valid_pol_ids
            )).unlink()

    def button_confirm(self):
        for order in self:
            if not order.atpm_warranty:
                continue

            po_lines = order.order_line.filtered(lambda l: l.product_id)

            warranty_map = {
                wl.purchase_line_id.id: wl
                for wl in order.warranty_line_ids
            }

            for line in po_lines:
                wl = warranty_map.get(line.id)
                if not wl or not wl.lot_id:
                    raise UserError(
                        _("Please input lot/serial number before Confirm Order")
                    )

        return super().button_confirm()

    @api.onchange('atpm_warranty')
    def _onchange_atpm_warranty(self):
        for order in self:
            if order.atpm_warranty:
                order._sync_warranty_lines_from_po_lines()
            else:
                order.warranty_line_ids = [(5, 0, 0)]
            for line in order.order_line:
                if line.product_id:
                    line.discount = 100.0 if order.atpm_warranty else 0.0

    def write(self, vals):
        res = super().write(vals)
        if 'atpm_warranty' in vals:
            for order in self:
                for line in order.order_line:
                    if line.product_id:
                        line.discount = 100.0 if order.atpm_warranty else 0.0
                if order.atpm_warranty:
                    order._sync_warranty_lines_from_po_lines()
                else:
                    order.warranty_line_ids.unlink()
        if 'order_line' in vals:
            for order in self.filtered('atpm_warranty'):
                order._sync_warranty_lines_from_po_lines()
        return res


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    @api.onchange('product_id', 'product_qty', 'price_unit', 'name', 'date_planned')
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
            order._sync_warranty_lines_from_po_lines()
        return line

    def write(self, vals):
        res = super().write(vals)
        touched = {'product_id', 'product_qty', 'product_uom', 'name', 'date_planned'}
        if touched.intersection(vals.keys()):
            for line in self:
                if line.order_id.atpm_warranty:
                    if line.product_id and line.discount != 100.0:
                        line.discount = 100.0
                    line.order_id._sync_warranty_lines_from_po_lines()
        return res

    def unlink(self):
        orders = self.mapped('order_id')
        res = super().unlink()
        for order in orders.filtered('atpm_warranty'):
            order._sync_warranty_lines_from_po_lines()
        return res


class PurchaseOrderWarrantyLine(models.Model):
    _name = 'purchase.order.warranty.line'
    _description = 'Purchase Order Warranty Lot Line'
    _order = 'id desc'

    order_id = fields.Many2one('purchase.order', string='Purchase Order',
                               ondelete='cascade', index=True, required=True)
    purchase_line_id = fields.Many2one('purchase.order.line', string='Purchase Line',
                                       ondelete='cascade', index=True, required=True)

    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Quantity', required=True)
    product_uom = fields.Many2one('uom.uom', string='UoM', required=True)
    lot_id = fields.Many2one(
        'stock.lot',
        string='Lot/Serial Number',
        domain="[('product_id', '=', product_id), '|', ('company_id', '=', False), ('company_id', '=', order_id.company_id)]"
    )

    _sql_constraints = [
        ('uniq_order_pol', 'unique(order_id, purchase_line_id)',
         'A warranty line already exists for this Purchase Order line.'),
    ]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for line in self:
            if line.product_id:
                line.product_uom = line.product_id.uom_id

    @api.onchange('purchase_line_id')
    def _onchange_purchase_line_id(self):
        for wl in self:
            pol = wl.purchase_line_id
            if not pol:
                continue
            wl.order_id = pol.order_id
            wl.product_id = pol.product_id
            wl.product_uom = pol.product_uom
            wl.quantity = pol.product_qty


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    def _sync_warranty_lot_from_sml(self):
        """When a move line (incoming) has lot(s) for a POL, try to push unique lot to the warranty line."""
        for sml in self:
            move = sml.move_id
            pol = move.purchase_line_id
            if not pol:
                continue
            order = pol.order_id
            if not order.atpm_warranty:
                continue

            wl = self.env['purchase.order.warranty.line'].search([
                ('order_id', '=', order.id),
                ('purchase_line_id', '=', pol.id),
            ], limit=1)
            if not wl:
                wl = self.env['purchase.order.warranty.line'].create({
                    'order_id': order.id,
                    'purchase_line_id': pol.id,
                    'product_id': pol.product_id.id,
                    'product_uom': pol.product_uom.id,
                    'quantity': pol.product_qty,
                })

            mls = pol.move_ids.move_line_ids.filtered(
                lambda ml: ml.picking_id
                and ml.picking_id.picking_type_id.code == 'incoming'
                and ml.lot_id
            )
            lots = mls.mapped('lot_id').filtered(lambda l: l)
            if len(lots) == 1:
                if wl.lot_id != lots[0]:
                    wl.lot_id = lots[0].id
            else:
                if not lots and wl.lot_id:
                    wl.lot_id = False

    @api.model
    def create(self, vals):
        rec = super().create(vals)
        rec._sync_warranty_lot_from_sml()
        return rec

    def write(self, vals):
        res = super().write(vals)
        self._sync_warranty_lot_from_sml()
        return res

    def unlink(self):
        pols = self.mapped('move_id.purchase_line_id')
        res = super().unlink()
        for pol in pols:
            if pol and pol.order_id.atpm_warranty:
                pol.order_id._sync_warranty_lines_from_po_lines()
        return res