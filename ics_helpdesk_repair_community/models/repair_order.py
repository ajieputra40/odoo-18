# -*- coding: utf-8 -*-

from odoo import _, fields, models, api
from odoo.exceptions import UserError


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    ticket_id = fields.Many2one(
        'ticket.helpdesk',
        string='Helpdesk Ticket',
        help='Helpdesk ticket that initiated this repair order.',
        ondelete='set null',
    )

    @api.onchange('lot_id')
    def _onchange_lot_id(self):
        if self.lot_id:
            self.partner_id = self.lot_id.last_delivery_partner_id.id if self.lot_id.last_delivery_partner_id else False

    def action_view_helpdesk_ticket(self):
        self.ensure_one()
        if not self.ticket_id:
            raise UserError(_('This repair order is not linked to a helpdesk ticket.'))

        return {
            'type': 'ir.actions.act_window',
            'name': _('Helpdesk Ticket'),
            'res_model': 'ticket.helpdesk',
            'view_mode': 'form',
            'res_id': self.ticket_id.id,
            'target': 'current',
        }
