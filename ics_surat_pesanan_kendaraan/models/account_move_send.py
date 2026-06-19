# -*- coding: utf-8 -*-

from odoo import models, api


class AccountMoveSend(models.AbstractModel):
    _inherit = 'account.move.send'

    @api.model
    def _get_default_pdf_report_id(self, move):
        return (
            self.env.ref('ics_surat_pesanan_kendaraan.report_custom_invoice')
        )
