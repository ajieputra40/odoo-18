# -*- coding: utf-8 -*-

from collections import defaultdict

from odoo import models, _


class StockMove(models.Model):
    _inherit = "stock.move"

    def name_get(self):
        res = []
        for move in self:
            res.append((move.id, '%s%s%s > %s - %s' % (
                move.picking_id.origin and '%s/' % move.picking_id.origin or '',
                move.product_id.code and '%s: ' % move.product_id.code or '',
                move.location_id.name, move.location_dest_id.name,
                move.product_id.display_name)))
        return res

    def _generate_serial_move_line_ics_custom_commands(
        self,
        lot_names,
        quantities=None,
        origin_move_line=None,
        packages=None,
        expirations=None,
    ):
        """
        :param lot_names: list of lot/serial names
        :param quantities: list of numbers, same order as lot_names
        """
        self.ensure_one()

        # normalize quantities (default 1.0)
        quantities = quantities or []
        if len(quantities) < len(lot_names):
            quantities += [1.0] * (len(lot_names) - len(quantities))
        elif len(quantities) > len(lot_names):
            quantities = quantities[:len(lot_names)]

        # Select the right move lines depending of the picking type configuration.
        move_lines = self.move_line_ids.filtered(lambda ml: not ml.lot_id and not ml.lot_name)

        loc_dest = origin_move_line and origin_move_line.location_dest_id
        move_line_vals = {
            'picking_id': self.picking_id.id,
            'location_id': self.location_id.id,
            'product_id': self.product_id.id,
            'product_uom_id': self.product_id.uom_id.id,
            'quantity': 1,  # will be overwritten per line
        }
        if origin_move_line:
            move_line_vals.update({
                'owner_id': origin_move_line.owner_id.id,
                'quantity': origin_move_line.quantity or 1,  # default; still overridden below
            })

        move_lines_commands = []
        qty_by_location = defaultdict(float)

        lots = self.env['stock.lot'].search([('name', 'in', lot_names)])

        for lot_name, qty in zip(lot_names, quantities):
            # ensure number, fallback to 1.0
            try:
                qty = float(qty) if qty is not None else 1.0
            except Exception:
                qty = 1.0
            if qty <= 0:
                qty = 1.0

            lot = lots.filtered(lambda x: x.name == lot_name)

            if move_lines:
                move_lines_commands.append((1, move_lines[0].id, {
                    'lot_name': lot_name,
                    'quantity': qty,
                    'lot_id': lot.id if self.picking_id.picking_type_code != "incoming" else False,
                }))
                qty_by_location[move_lines[0].location_dest_id.id] += qty
                move_lines = move_lines[1:]
            else:
                loc = (loc_dest or self.location_dest_id._get_putaway_strategy(
                    self.product_id, quantity=qty, packaging=self.product_packaging_id, additional_qty=qty_by_location))
                move_line_cmd = dict(
                    move_line_vals,
                    lot_name=lot_name,
                    lot_id=lot.id if self.picking_id.picking_type_code != "incoming" else False,
                    location_dest_id=loc.id,
                    quantity=qty,
                )
                move_lines_commands.append((0, 0, move_line_cmd))
                qty_by_location[loc.id] += qty

        return move_lines_commands

