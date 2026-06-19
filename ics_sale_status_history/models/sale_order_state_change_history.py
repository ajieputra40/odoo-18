# -*- coding: utf-8 -*-

from odoo import models, fields


class SaleOrderStateChangeHistory(models.Model):
    _name = 'sale.order.state.change.history'
    _description = 'Sale Order State Change History'
    _order = 'change_date desc'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sale Order',
        required=True,
        ondelete='cascade'
    )
    quotation_status = fields.Char(
        string='Quotation Status',
        help='Displays the latest Quotation Status'
    )
    change_by = fields.Many2one(
        'res.users',
        string='Change By',
        readonly=True,
        required=True,
        help='Will be filled with the user who changed the quotation status'
    )
    change_date = fields.Datetime(
        string='Change Date',
        readonly=True,
        required=True,
        default=fields.Datetime.now,
        help='Displays the date and time of the quotation status change'
    )
