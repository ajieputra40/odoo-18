# -*- coding: utf-8 -*-

from odoo import models, fields
from odoo.tools.safe_eval import safe_eval


class AccountMove(models.Model):
    _inherit = 'account.move'

    partner_bank_id = fields.Many2one(default=lambda self: self.env.company.recipient_bank_id.id)

    def _get_invoice_report_filename(self, extension='pdf'):
        self.ensure_one()
        report_id = self.partner_id.invoice_template_pdf_report_id or self.env.ref('ics_surat_pesanan_kendaraan.report_custom_invoice')
        file_name = safe_eval(report_id.print_report_name, {'object': self})
        return f"{file_name.replace('/', '_')}.{extension}"
