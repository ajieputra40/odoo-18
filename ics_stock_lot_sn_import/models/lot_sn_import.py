# -*- coding: utf-8 -*-

from datetime import datetime
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class LotSNImport(models.Model):
    _name = 'lot.sn.import'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Lot SN Import"

    package_reference = fields.Many2one(
        'stock.quant.package', string='Package Reference', required=False)
    picking = fields.Many2one(
        'stock.picking', string="Receipt Number", required=False)
    picking_line = fields.Many2one(
        'stock.move', string="Receipt Line", required=False)
    product_id = fields.Many2one(
        'product.product', string='Product', store=True, copy=False, readonly=False,)
    is_generate = fields.Boolean(string='Generate Lot/SN')
    next_serial = fields.Char(
        string='First SN', compute='_compute_next_serial', store=True, copy=False)
    next_serial_count = fields.Float(
        string='Number of SN', store=True, copy=False)
    lot_sn_import_detail_ids = fields.One2many(
        'lot.sn.import.detail', 'lot_sn_id', string="Detail Lines", copy=False)
    state = fields.Selection([
        ('unlink', 'Unlink'),
        ('linked', 'linked'),
        ('error', 'Error')],
        default='unlink',
        copy=False,
        string="State",
        tracking=True)
    display_clear_all = fields.Boolean(
        string="Display Clear All", copy=False, store=True, compute="compute_display_clear_all")
    response_message = fields.Text(
        string="Response Message", copy=False, store=True)

    @api.depends('lot_sn_import_detail_ids')
    def compute_display_clear_all(self):
        for record in self:
            visible = True
            if not record.lot_sn_import_detail_ids:
                visible = False
                record.display_clear_all = visible
            else:
                visible = True
                record.display_clear_all = visible

    @api.onchange('picking_line')
    def compute_picking_line(self):
        for sli in self:
            sli.product_id = sli.picking_line.product_id.id
            sli.next_serial_count = sli.picking_line.product_uom_qty - \
                sli.picking_line.quantity_done

    # Method assign Lot/serial Number
    def assign_generate_serial_numbers(self, next_serial_count=False):
        """ This method will generate `lot_name` from a string (field
        `next_serial`) and create a move line for each generated `lot_name`.
        """
        self.ensure_one()
        lot_names = self.env['stock.lot'].generate_lot_names(
            self.next_serial, next_serial_count or int(self.next_serial_count))
        move_lines_commands = self._generate_serial_move_line_commands(
            lot_names)
        self.write({'lot_sn_import_detail_ids': move_lines_commands})
        return True

    def action_clear_lot_serial_numbers(self):
        self.ensure_one()
        self.lot_sn_import_detail_ids.unlink()

    # Mengatur display name Lot/SN Import
    def name_get(self):
        result = []
        for rec in self:
            result.append((rec.id, '%s' % (rec.picking.name)))
        return result

    # Button Import  ke Stock Move (Masuk ke Package dan otomatis terpanggil di TRANSFER / PURCHASE)
    def import_stock_move(self):
        for record in self:
            if record.package_reference.location_id and record.package_reference.location_id != record.picking.location_dest_id:
                raise ValidationError("Can't Link! location of package != destination Location of receipt")

            if record.next_serial_count > record.picking_line.product_uom_qty:
                raise ValidationError("Can't Link! Qty to link greater than Demand Qty")

            if record.state == 'error':
                raise ValidationError(_('Please check the error message!'))

            if not record.package_reference:
                raise ValidationError(_('Package Reference is not set please check!'))

            if not record.picking:
                raise ValidationError(_('Receipt Number is not set please check!'))

            if not record.picking_line:
                raise ValidationError(_('Receipt Line is not set please check!'))

            if record.picking.state in ('done','cancel'):
                raise ValidationError(_("Can't Link Done or Cancel Receipt"))

            quant_package = self.env['stock.quant.package'].search(
                [('name', '=', record.package_reference.name)], limit=1)
            if quant_package:
                quant_list = []
                quant = self.env['stock.quant']
                for detail in record.lot_sn_import_detail_ids:
                    # Cek expiration date
                    expiration_date_str = detail.expiration_date
                    if expiration_date_str:
                        # Assuming the date is in the format 'YYYY-MM-DD'. Adjust the format as needed.
                        expiration_date = datetime.strptime(
                            expiration_date_str, '%m/%d/%Y').date()
                    else:
                        expiration_date = fields.Datetime.now()

                    stock_lot_obj = self.env['stock.lot'].search(
                        [('name', '=', detail.lot_sn)])

                    if stock_lot_obj:
                        for lot in stock_lot_obj:
                            existing_quant = quant.search(
                                [('product_id', '=', detail.product_id.id), ('lot_id', '=', lot.id)])
                            if existing_quant:
                                quant_list.append(existing_quant.id)
                            else:
                                created_quant = quant.create({
                                    'lot_id': lot.id,
                                    'expiration_date': expiration_date,
                                    'product_id': detail.product_id.id,
                                    'quantity': 1,
                                    'available_quantity': detail.available_quantity,
                                    'reserved_quantity': 1,
                                    'package_id': quant_package.id,
                                })
                                quant_list.append(created_quant.id)

                    else:
                        vals = {
                            'name': detail.lot_sn,
                            'product_id': detail.product_id.id,
                            'company_id': self.env.company.id,
                        }

                        created_lot = self.env['stock.lot'].create(vals)
                        # Preserve real move quantity while letting Odoo compute availability/reservations
                        quantity = detail.quantity or 1
                        created_quant = quant.create({
                            'lot_id': stock_lot_obj.id if stock_lot_obj else created_lot.id,
                            'expiration_date': expiration_date,
                            'product_id': detail.product_id.id,
                            'quantity': quantity,
                            'reserved_quantity': 0,
                            'package_id': quant_package.id,
                        })
                        quant_list.append(created_quant.id)

                quant_package.write({
                    'quant_ids': [(6, 0, quant_list)]

                })

                for line, quant_line in zip(record.picking_line.move_line_ids, record.package_reference.quant_ids):
                    line.lot_id = quant_line.lot_id.id
                    line.lot_name = quant_line.lot_id.name
                    line.qty_done = line.reserved_uom_qty

            record.state = 'linked'

    # Button Unlink dari stock.move
    def unlink_stock_move(self):
        for record in self:
            # (1) Unlink stock quant
            quant_package = self.env['stock.quant.package'].search(
                [('name', '=', record.package_reference.name)], limit=1)
            if quant_package:
                move_ids = self.env['stock.move'].search(
                    [('state', '!=', 'done')]).ids
                for detail in record.lot_sn_import_detail_ids:
                    domain = [
                        ('package_id', '=', quant_package.id),
                    ]
                    quants = self.env['stock.quant'].search(domain)
                    quants.sudo().unlink()
            # (2) Unlink import line
            record.lot_sn_import_detail_ids.unlink()
            # (3) Unlink lot_id  in stock  move line
            for line in record.picking_line.move_line_ids:
                line.lot_id = False
                line.lot_name = ''
                line.qty_done = 0
            # (4) write state become unlink
            record.state = 'unlink'

    # Copy-Paste lot_sn
    @api.onchange('lot_sn_import_detail_ids')
    def _onchange_move_line_ids(self):
        breaking_char = '\n'
        move_lines = self.lot_sn_import_detail_ids

        for move_line in move_lines:
            # Look if the `lot_name` contains multiple values.
            if breaking_char in (move_line.lot_sn or ''):
                split_lines = move_line.lot_sn.split(breaking_char)
                split_lines = list(filter(None, split_lines))
                move_line.lot_sn = split_lines[0] if split_lines else ''
                move_lines_commands = self._generate_serial_move_line_commands(
                    split_lines[1:],
                    origin_move_line=move_line,
                )
                if self.picking:
                    self.update(
                        {'lot_sn_import_detail_ids': move_lines_commands})
                else:
                    self.update(
                        {'lot_sn_import_detail_ids': move_lines_commands})
                existing_lots = self.env['stock.lot'].search([
                    ('product_id', '=', self.product_id.id),
                    ('name', 'in', split_lines),
                ])
                if existing_lots:
                    return {
                        'warning': {'title': _('Warning'), 'message': _('Existing Serial Numbers (%s). Please correct the serial numbers encoded.') % ','.join(existing_lots.mapped('display_name'))}
                    }
                break

    def _generate_serial_move_line_commands(self, lot_names, origin_move_line=None):
        self.ensure_one()

        # Select the right move lines depending on the picking type configuration.
        move_lines = self.lot_sn_import_detail_ids.filtered(
            lambda ml: not ml.lot_sn and not ml.lot_sn)
        move_line_vals = {
            'product_id': self.product_id.id,
        }
        move_lines_commands = []
        qty_by_location = defaultdict(float)

        for lot_sn in lot_names:
            # We write the lot name on an existing move line (if we have still one)...
            if move_lines:
                move_lines_commands.append((1, move_lines[0].id, {
                    'lot_sn': lot_sn,
                }))
                move_lines = move_lines[1:]
            # ... or create a new move line with the serial name.
            else:
                move_lines_commands.append((0, 0, {
                    'lot_sn': lot_sn,
                    'lot_sn_id': self.id,
                }))
        return move_lines_commands

    # Copy-Paste expiration_date
    @api.onchange('lot_sn_import_detail_ids')
    def _onchange_expiration_date_line_ids(self):
        breaking_char = '\n'
        move_lines = self.lot_sn_import_detail_ids

        for move_line in move_lines:
            # Look if the `lot_name` contains multiple values.
            if breaking_char in (move_line.expiration_date or ''):
                split_lines = move_line.expiration_date.split(breaking_char)
                split_lines = list(filter(None, split_lines))
                move_line.expiration_date = split_lines[0] if split_lines else ''
                move_lines_commands = self._generate_expiration_date_move_line_commands(
                    split_lines[1:],
                    origin_move_line=move_line,
                )
                if self.picking:
                    self.update(
                        {'lot_sn_import_detail_ids': move_lines_commands})
                else:
                    self.update(
                        {'lot_sn_import_detail_ids': move_lines_commands})
                existing_lots = self.env['stock.lot'].search([
                    ('product_id', '=', self.product_id.id),
                    ('name', 'in', split_lines),
                ])
                if existing_lots:
                    return {
                        'warning': {'title': _('Warning'), 'message': _('Existing Serial Numbers (%s). Please correct the serial numbers encoded.') % ','.join(existing_lots.mapped('display_name'))}
                    }
                break

    def _generate_expiration_date_move_line_commands(self, expiration_date, origin_move_line=None):
        self.ensure_one()

        # Select the right move lines depending on the picking type configuration.
        move_lines = self.lot_sn_import_detail_ids.filtered(
            lambda ml: not ml.expiration_date and not ml.expiration_date)

        move_lines_commands = []
        qty_by_location = defaultdict(float)

        for expiration_date in expiration_date:
            # We write the lot name on an existing move line (if we have still one)...
            if move_lines:
                move_lines_commands.append((1, move_lines[0].id, {
                    'expiration_date': expiration_date,
                }))
                move_lines = move_lines[1:]
            # ... or create a new move line with the serial name.
            else:
                move_lines_commands.append((0, 0, {
                    'expiration_date': expiration_date,
                    'lot_sn_id': self.id,
                }))
        return move_lines_commands

    # compute next serial

    @api.depends('product_id', 'is_generate')
    def _compute_next_serial(self):
        for record in self:
            new_serial_number = ''
            if record.product_id.tracking != 'none' and record.package_reference:
                last_sn = self.env['stock.lot'].search(
                    [('product_id', '=', record.product_id.id)], order='name desc', limit=1)
                if last_sn:
                    last_serial_number = last_sn.name
                    try:
                        numeric_value = int(last_serial_number)
                        new_serial_number = str(numeric_value + 1)
                    except ValueError:
                        new_serial_number = last_serial_number + '1'
                else:
                    new_serial_number = record.package_reference.name + '1'

            record.next_serial = new_serial_number
