# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountMove(models.Model):
    _inherit = 'account.move'

    leasing_request_id = fields.Many2one(
        'leasing.request',
        string='Leasing Account No.',
    )
    leasing_partner_id = fields.Many2one(
        'res.partner',
        string='Leasing Account',
    )
    leasing_invoice_id = fields.Many2one(
        'account.move',
        string='Leasing Invoice',
    )