# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import models, fields, api
from odoo.exceptions import UserError


class DPReconcileWizard(models.TransientModel):
    _name = 'dp.reconcile.wizard'
    _description = 'Down Payment Reconcile Wizard'

    line_ids = fields.One2many('dp.reconcile.wizard.line', 'dp_reconcile_id')
    invoice_id = fields.Many2one('account.move')
    total_amount = fields.Monetary(compute='_compute_total_amount', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', related="invoice_id.currency_id", readonly=True)
    partner_id = fields.Many2one('res.partner', related='invoice_id.partner_id', readonly=True)
    sale_ids = fields.Many2many("sale.order", compute="_compute_sale_ids")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        invoice_id = self.env.context.get("active_id")
        if 'invoice_id' in fields_list and invoice_id:
            res['invoice_id'] = invoice_id
        return res

    @api.depends('line_ids.amount')
    def _compute_total_amount(self):
        for wizard in self:
            wizard.total_amount = sum(wizard.line_ids.mapped('amount'))

    @api.depends(
        "invoice_id",
        "invoice_id.invoice_line_ids",
        "invoice_id.invoice_line_ids.sale_line_ids",
        "invoice_id.invoice_line_ids.sale_line_ids.order_id",
    )
    def _compute_sale_ids(self):
        # Build a map once per unique invoice, not per record
        invoices = self.mapped("invoice_id")
        inv_to_sales = {
            inv.id: inv.mapped("invoice_line_ids.sale_line_ids.order_id")
            for inv in invoices
        }

        empty_sales = self.env["sale.order"]
        for rec in self:
            rec.sale_ids = inv_to_sales.get(rec.invoice_id.id, empty_sales)

    @api.onchange('invoice_id')
    def _onchange_invoice_id(self):
        """Batasi kandidat DP di baris: partner sama & belum reconcile."""
        if not self.invoice_id:
            return {}
        return {
            'domain': {
                'line_ids.so_downpayment_id': [
                    ('partner_id', '=', self.invoice_id.partner_id.id),
                    ('is_reconcile', '=', False),
                ]
            }
        }

    def action_reconcile(self):
        self.ensure_one()
        inv = self.invoice_id

        if not inv or inv.state != 'posted':
            raise UserError("Invoice harus 'Posted' sebelum melakukan DP Reconcile.")
        if not self.line_ids:
            raise UserError("Tambahkan minimal satu baris SO Downpayment.")
        partners = set(self.line_ids.mapped('partner_id.id'))
        if partners != {inv.partner_id.id}:
            raise UserError("Semua baris DP harus untuk partner yang sama dengan invoice.")
        companies = set(self.line_ids.mapped(lambda l: l.so_downpayment_id.company_id.id or inv.company_id.id))
        if companies != {inv.company_id.id}:
            raise UserError("Semua baris DP harus untuk company yang sama dengan invoice.")
        if self.total_amount > inv.amount_residual:
            raise UserError(
                "Total Down Payment (%.2f) melebihi sisa piutang invoice (%.2f)."
                % (self.total_amount, inv.amount_residual)
            )

        company = inv.company_id
        dp_journal = company.dp_journal_id
        dp_account = company.dp_account_id
        booking_fee_account = company.booking_fee_account_id
        if not dp_journal:
            raise UserError("Konfigurasi Company belum lengkap. Isi 'DP Journal' di Company.")

        payment_types = set(self.line_ids.mapped('so_downpayment_id.payment_type'))

        if 'down_payment' in payment_types and not dp_account:
            raise UserError("Konfigurasi Company belum lengkap. Isi 'SO DP Account' di Company untuk Down Payment.")
        if 'booking_fee' in payment_types and not booking_fee_account:
            raise UserError("Konfigurasi Company belum lengkap. Isi 'SO Booking Fee Account' di Company untuk Booking Fee.")
        if dp_journal.type != 'general':
            raise UserError("DP Journal harus bertipe General (Miscellaneous), bukan Sale/Purchase.")

        with self.env.cr.savepoint():
            move = self._create_journal_entry(dp_journal, dp_account, booking_fee_account)

            ar_account = inv.partner_id.property_account_receivable_id
            ar_from_move = move.line_ids.filtered(lambda l: l.account_id.id == ar_account.id and not l.reconciled)
            ar_from_inv = inv.line_ids.filtered(lambda l: l.account_id.id == ar_account.id and not l.reconciled)

            if not ar_from_move:
                raise UserError("Tidak ditemukan baris AR pada jurnal DP.")
            if not ar_from_inv:
                raise UserError("Tidak ditemukan baris AR pada invoice untuk direkonsiliasi.")

            (ar_from_move | ar_from_inv).with_context(no_mail=True).reconcile()

            dp_ids = self.env['so.downpayment'].browse(self.line_ids.mapped('so_downpayment_id.id'))
            dp_ids.write({'is_reconcile': True})

        view_id = self.env.ref('account.view_move_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': 'DP Journal Entry',
            'res_model': 'account.move',
            'view_mode': 'form',
            'views': [(view_id, 'form')],
            'res_id': move.id,
            'target': 'current',
            'context': {'default_move_type': 'entry'},
        }

    def _create_journal_entry(self, dp_journal, dp_account, booking_fee_account):
        """Buat move type 'entry' (misc) untuk memindahkan DP -> AR."""
        self.ensure_one()
        inv = self.invoice_id
        ar_account = inv.partner_id.property_account_receivable_id
        account_by_payment = {
            'down_payment': dp_account,
            'booking_fee': booking_fee_account,
        }
        selection_labels = dict(self.env['so.downpayment']._fields['payment_type'].selection)
        totals = defaultdict(lambda: {'amount': 0.0, 'names': [], 'partner_id': False})

        vals = {
            'journal_id': dp_journal.id,
            'date': fields.Date.context_today(self),
            'ref': inv.name,
            'move_type': 'entry',
            'line_ids': [],
        }

        for line in self.line_ids:
            dp_record = line.so_downpayment_id
            payment_type = dp_record.payment_type
            partner_id = line.partner_id.id
            if payment_type not in account_by_payment:
                raise UserError(
                    "Tidak ditemukan konfigurasi akun untuk tipe pembayaran %s." % (
                        payment_type or 'kosong'
                    )
                )
            bucket = totals[payment_type]
            bucket['amount'] += line.amount or 0.0
            if dp_record.name:
                bucket['names'].append(dp_record.name)
            bucket['partner_id'] = partner_id

        total_credit = 0.0
        if not totals:
            raise UserError("Tidak ada nilai DP yang dapat diproses.")

        for payment_type, data in totals.items():
            account = account_by_payment[payment_type]
            if not account:
                raise UserError("Tidak ditemukan konfigurasi akun untuk tipe pembayaran %s." % selection_labels.get(payment_type, payment_type))
            line_name = ', '.join(filter(None, data['names'])) or selection_labels.get(payment_type, payment_type)
            vals['line_ids'].append((0, 0, {
                'account_id': account.id,
                'partner_id': data['partner_id'],
                'debit': data['amount'],
                'credit': 0.0,
                'name': line_name,
            }))
            total_credit += data['amount']

        if not total_credit:
            raise UserError("Total Down Payment bernilai nol.")

        partner_id = self.line_ids[:1].partner_id.id if self.line_ids else False
        vals['line_ids'].append((0, 0, {
            'account_id': ar_account.id,
            'partner_id': partner_id,
            'debit': 0.0,
            'credit': total_credit,
            'name': inv.name,
        }))

        move = self.env['account.move'].with_context(default_move_type='entry').create(vals)
        move.action_post()
        return move


class DPReconcileWizardLine(models.TransientModel):
    _name = 'dp.reconcile.wizard.line'
    _description = 'Down Payment Reconcile Wizard Line'

    dp_reconcile_id = fields.Many2one("dp.reconcile.wizard")
    so_downpayment_id = fields.Many2one(
        'so.downpayment',
        string='SO Downpayments',
        help='Select related Sales Order Downpayments',
    )
    sale_order_id = fields.Many2one(related="so_downpayment_id.sale_order_id", readonly=True)
    partner_id = fields.Many2one(related="so_downpayment_id.partner_id", readonly=True)
    amount = fields.Monetary(related="so_downpayment_id.amount", readonly=True)
    currency_id = fields.Many2one(related="so_downpayment_id.currency_id", readonly=True)
    invoice_id = fields.Many2one(related="dp_reconcile_id.invoice_id", readonly=True)
