# -*- coding: utf-8 -*-

from datetime import datetime

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class TicketHelpdesk(models.Model):
    _inherit = 'ticket.helpdesk'

    def _get_repair_state_selection(self):
        return self.env['repair.order']._fields['state'].selection

    branch_id = fields.Many2one(
        'res.company',
        string='Branch',
        default=lambda self: self.env.company,
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        compute='_compute_company',
        store=True,
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        help='Product related to the reported issue.'
    )
    lot_id = fields.Many2one(
        'stock.lot',
        string='Lot/Serial Number',
        help='Serial number associated with the product.',
    )
    vin_no = fields.Char(
        string='VIN Number',
        related='lot_id.skel_number',
        store=True,
        readonly=True,
    )
    dynamo_no = fields.Char(
        string='Dynamo Number',
        related='lot_id.engine_number',
        store=True,
        readonly=True,
    )
    stnk_number = fields.Char(
        string='Plat Number',
        related='lot_id.stnk_number',
        store=True,
        readonly=False,
        help='Registration number for the vehicle.',
    )
    odometer_actual_km = fields.Integer(
        string='Odometer Actual (KM)',
        help='Recorded mileage from the customer.',
    )
    warranty_claim_request_ids = fields.Many2many(
        'warranty.claim.request',
        'ticket_helpdesk_warranty_rel',
        'ticket_id',
        'claim_id',
        string='Warranty Name',
        help='Warranty claims linked to this ticket.',
    )
    warranty_line_ids = fields.One2many(
        'ticket.helpdesk.warranty.line',
        'ticket_id',
        string='Warranty Claim Request Lines',
        copy=False,
    )
    repair_order_ids = fields.One2many(
        'repair.order',
        'ticket_id',
        string='Repair Orders',
        copy=False,
    )
    repair_order_count = fields.Integer(
        string='Repair Orders',
        compute='_compute_repair_order_count',
        store=False,
    )
    last_repair_id = fields.Many2one(
        'repair.order',
        string='Last Repair Order',
        compute='_compute_last_repair_info',
        store=False,
    )
    repair_state = fields.Selection(
        selection='_get_repair_state_selection',
        string='Repair Status',
        compute='_compute_last_repair_info',
        store=False,
    )
    is_show_repair = fields.Boolean(
        string='Show Repair',
        help='Indicates if the repair options should be shown.',
        compute='_compute_is_show_repair',
        store=False,
    )
    description = fields.Text(required=False)

    @api.depends('repair_order_ids', 'repair_order_ids.state', 'repair_order_ids.write_date', 'repair_order_ids.create_date')
    def _compute_last_repair_info(self):
        for ticket in self:
            last_repair = ticket.repair_order_ids.sorted(
                key=lambda r: (r.write_date or r.create_date or datetime.min, r.id),
                reverse=True,
            )[:1]
            ticket.last_repair_id = last_repair if last_repair else False
            ticket.repair_state = last_repair.state if last_repair else False

    @api.depends('ticket_type_id')
    def _compute_is_show_repair(self):
        for ticket in self:
            ticket.is_show_repair = ticket.ticket_type_id and ticket.ticket_type_id.name == 'Repair'

    @api.depends('repair_order_ids')
    def _compute_repair_order_count(self):
        for ticket in self:
            ticket.repair_order_count = len(ticket.repair_order_ids)

    @api.depends('branch_id')
    def _compute_company(self):
        for record in self:
            record.company_id = record.branch_id.parent_id or record.branch_id

    @api.onchange('lot_id')
    def _onchange_lot_id(self):
        if self.lot_id:
            self.product_id = self.lot_id.product_id.id if self.lot_id.product_id else False
            self.customer_id = self.lot_id.last_delivery_partner_id.id if self.lot_id.last_delivery_partner_id else False

    def action_compute_warranty_lines(self):
        for ticket in self:
            claims = ticket.warranty_claim_request_ids
            if not claims:
                ticket.warranty_line_ids = [(5, 0, 0)]
                return

            ticket._ensure_claims_consistency(claims)

            claim_lines = claims.mapped('line_ids')
            if not claim_lines:
                raise UserError(_('The selected warranty claim requests do not contain any lines.'))

            new_commands = [Command.clear()]
            seen_line_ids = set()
            for claim_line in claim_lines:
                if claim_line.id in seen_line_ids:
                    continue
                seen_line_ids.add(claim_line.id)
                new_commands.append(Command.create({
                    'claim_line_id': claim_line.id,
                }))

            ticket.warranty_line_ids = new_commands
        return True

    def action_create_repair_order(self):
        self.ensure_one()
        ticket = self

        # Hard fail early — avoids work below if invalid
        if ticket.odometer_actual_km <= 0:
            raise ValidationError(_('Odometer Actual (KM) must be greater than zero to create a repair order.'))

        claims = ticket.warranty_claim_request_ids

        # Ensure claims consistency only when present
        if claims:
            ticket._ensure_claims_consistency(claims)
            valid_claims = claims.filtered(
                lambda c: not c.odometer_km or ticket.odometer_actual_km <= c.odometer_km
            )
            invalid_claims = claims - valid_claims
        else:
            valid_claims = self.env['warranty.claim.request']
            invalid_claims = self.env['warranty.claim.request']

        # Prepare (optional) notification – compute names only if needed
        notification = None
        if invalid_claims:
            invalid_names = ', '.join(invalid_claims.mapped('name'))
            notification = {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'warning',
                    'sticky': True,
                    'message': _('These claims exceed the warranty odometer limit: %s') % invalid_names,
                }
            }

        # Prepare repair order values
        repair_vals = {
            'ticket_id': ticket.id,
            'partner_id': ticket.customer_id.id or False,
            'product_id': ticket.product_id.id or False,
            'lot_id': ticket.lot_id.id or False,
            'odometer_actual_km': ticket.odometer_actual_km,
            'warranty_claim_request_ids': [Command.set(valid_claims.ids)],
        }

        # Aggregate operation commands from claims (skip empty returns)
        ops_cmds = []
        for claim in valid_claims:
            ops = claim._prepare_operation_commands()
            if ops:
                ops_cmds.extend(ops)
        if ops_cmds:
            repair_vals['move_ids'] = ops_cmds

        # Create repair & update claims
        repair = self.env['repair.order'].create(repair_vals)
        valid_claims.write({'repair_id': repair.id})
        valid_claims.action_in_progress_change_state()

        # If we had a warning, chain the next action to open the repair
        if notification:
            notification['params']['next'] = {
                'type': 'ir.actions.act_window',
                'name': _('Repair Order'),
                'res_model': 'repair.order',
                'res_id': repair.id,
                'views': [(False, 'form')],
            }
            return notification

        # Default: open the created repair
        return {
            'type': 'ir.actions.act_window',
            'name': _('Repair Order'),
            'res_model': 'repair.order',
            'view_mode': 'form',
            'res_id': repair.id,
            'target': 'current',
        }

    def action_view_repair_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Repair Orders'),
            'res_model': 'repair.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.repair_order_ids.ids)],
            'context': {'default_ticket_id': self.id},
            'target': 'current',
        }

    def action_view_repair_history(self):
        self.ensure_one()
        if not self.lot_id:
            raise UserError(_('Please set a Serial Number on the ticket to view repair history.'))

        domain = [('lot_id', '=', self.lot_id.id)]

        return {
            'type': 'ir.actions.act_window',
            'name': _('Repair History'),
            'res_model': 'repair.order.history',
            'view_mode': 'list',
            'domain': domain,
            'target': 'current',
        }

    def _ensure_claims_consistency(self, claims):
        self.ensure_one()
        customer = self.customer_id
        lot = self.lot_id
        product = self.product_id

        if lot:
            inconsistent_lot = claims.filtered(lambda claim: claim.lot_id and claim.lot_id != lot)
            if inconsistent_lot:
                raise UserError(_('All selected warranty claims must match the serial number chosen on the ticket.'))

        if product:
            inconsistent_product = claims.filtered(lambda claim: claim.product_id and claim.product_id != product)
            if inconsistent_product:
                raise UserError(_('All selected warranty claims must refer to the same product as the ticket.'))

        if not customer and claims.mapped('partner_id'):
            customer_ids = claims.mapped('partner_id')
            if len(customer_ids) > 1:
                raise UserError(_('All selected warranty claims must belong to the same customer.'))
            self.customer_id = customer_ids[0]

        if not product and claims.mapped('product_id'):
            product_ids = claims.mapped('product_id')
            if len(product_ids) == 1:
                self.product_id = product_ids[0]

        if not lot and claims.mapped('lot_id'):
            lot_ids = claims.mapped('lot_id')
            if len(lot_ids) == 1:
                self.lot_id = lot_ids[0]
