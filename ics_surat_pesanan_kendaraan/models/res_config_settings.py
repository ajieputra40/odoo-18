# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    leasing_account_id = fields.Many2one(
        'partner.group',
        string="Leasing Account (SPK)",
        related='company_id.leasing_account_id',
        readonly=False
    )
    vehicle_registration_id = fields.Many2one(
        'partner.group',
        string="STNK/BPKB",
        related='company_id.vehicle_registration_id',
        readonly=False
    )
