# -*- coding: utf-8 -*-

from odoo import models, fields


class SoDownPaymentInherit(models.Model):
    _inherit = 'so.downpayment'

    spk_no = fields.Char(
        string="SPK No.",
        related="sale_order_id.spk_number"
    )
