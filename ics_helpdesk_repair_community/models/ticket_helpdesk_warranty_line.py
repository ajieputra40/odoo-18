# -*- coding: utf-8 -*-

from odoo import fields, models


class TicketHelpdeskWarrantyLine(models.Model):
    _name = 'ticket.helpdesk.warranty.line'
    _description = 'Helpdesk Ticket Warranty Line'
    _rec_name = 'claim_line_id'
    _order = 'id desc'

    ticket_id = fields.Many2one(
        'ticket.helpdesk',
        string='Ticket',
        required=True,
        ondelete='cascade',
    )
    claim_line_id = fields.Many2one(
        'warranty.claim.request.line',
        string='Warranty Name',
        required=True,
    )
    claim_id = fields.Many2one(
        'warranty.claim.request',
        string='Warranty Claim',
        related='claim_line_id.claim_request_id',
        store=True,
        readonly=True,
    )
    product_id = fields.Many2one(
        'product.product',
        string='Warranty Product',
        related='claim_line_id.product_id',
        store=True,
        readonly=True,
    )
    odometer_warranty_km = fields.Integer(
        string='Odometer Warranty (KM)',
        related='claim_id.odometer_km',
        store=True,
        readonly=True,
    )
    end_date_warranty = fields.Date(
        string='End Date Warranty',
        related='claim_id.end_date',
        store=True,
        readonly=True,
    )
    quantity = fields.Float(
        string='Quantity',
        related='claim_line_id.quantity',
        store=True,
        readonly=True,
    )
    uom_id = fields.Many2one(
        'uom.uom',
        string='UoM',
        related='product_id.uom_id',
        store=True,
        readonly=True,
    )
