# -*- coding: utf-8 -*-

from odoo import models, _, fields
from odoo.fields import Command
from odoo.exceptions import UserError


class SaleAdvancePaymentInv(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    invoicing_timesheet_enabled = fields.Boolean()

    date_start_invoice_timesheet = fields.Date()

    date_end_invoice_timesheet = fields.Date()

    def _create_invoices(self, sale_orders):
        invoices = super(SaleAdvancePaymentInv,
                         self)._create_invoices(sale_orders)
        draft_invoices = invoices.filtered(
            lambda inv: inv.state == 'draft')[:1]
        for sale in sale_orders:
            dp_sale_orders = sale.dp_sale_order_ids.filtered(lambda dp: dp.state == 'done')
            dp_sale_orders.write({
                'invoice_id': draft_invoices.id if draft_invoices else False
            })

        return invoices
