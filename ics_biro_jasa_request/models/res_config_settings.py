# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    biro_jasa_product_template_id = fields.Many2one(
        'product.product',
        string="Product",
        related='company_id.biro_jasa_product_template_id',
        readonly=False)