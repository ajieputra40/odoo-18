from odoo import fields, models


class TicketHelpdesk(models.Model):
    _inherit = 'ticket.helpdesk'

    child_serial_ids = fields.One2many(
        'stock.lot',
        related='lot_id.child_serial_ids',
        string='Child Serial Numbers',
        help='Serial numbers linked as children to the selected lot.',
        readonly=True,
    )
