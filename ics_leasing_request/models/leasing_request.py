# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class LeasingRequest(models.Model):
    _name = 'leasing.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Leasing Request'
    _order = 'create_date desc'

    name = fields.Char(
        string="Leasing Account No.",
        required=True,
        default=lambda self: _('New')
    )
    leasing_partner_id = fields.Many2one(
        'res.partner',
        string="Leasing Account",
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id.id
    )
    unit_price = fields.Monetary(
        string="Unit Price",
        currency_field='currency_id',
    )
    down_payment_amount = fields.Monetary(
        string="Down Payment Amount",
        currency_field='currency_id',
    )
    amount = fields.Monetary(
        string="Leasing Amount",
        currency_field='currency_id'
    )
    invoice_id = fields.Many2one('account.move', string='Invoice No.')
    partner_id = fields.Many2one('res.partner', string='Customer Name')
    sale_order_id = fields.Many2one('sale.order', string='SO No.')
    transfer_journal_id = fields.Many2one('account.move', string='Transfer Journal')
    leasing_invoice_id = fields.Many2one('account.move', string='Leasing Invoice No.')
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company, required=True
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("to_approve", "To be approved"),
            ("approved", "Approved"),
            ("done", "Done"),
            ("rejected", "Rejected"),
            ("canceled", "Cancelled"),
        ],
        default='draft',
        string='Status',
        tracking=True
    )
    is_reconcile = fields.Boolean()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('leasing.request') or _('New')
        return super().create(vals_list)

    @api.constrains('unit_price', 'down_payment_amount')
    def _check_positive_amounts(self):
        for rec in self:
            if rec.unit_price < 0:
                raise ValidationError(_("Unit Price cannot be negative."))
            if rec.down_payment_amount < 0:
                raise ValidationError(_("Down Payment Amount cannot be negative."))

    def button_draft(self):
        return self.write({"state": "draft"})

    def button_to_approve(self):
        return self.write({"state": "to_approve"})

    def button_approved(self):
        if self.sale_order_id.state not in ['sale']:
            self.sale_order_id.state = 'leasing_approved'
        return self.write({"state": "approved"})

    def button_rejected(self):
        return self.write({"state": "rejected"})

    def button_cancel(self):
        return self.write({"state": "canceled"})

    def action_post(self):
        return True

    def action_create_invoice(self):
        """Buat invoice ke leasing_partner (draft), set state ke 'done', lalu buka invoice."""
        self.ensure_one()
        rec = self

        rec._check_invoice_posted()

        if rec.state != 'approved':
            raise UserError(_("Create Invoice is only available in 'Approved' state."))

        if rec.leasing_invoice_id:
            return {
                "name": _("Leasing Invoice"),
                "type": "ir.actions.act_window",
                "res_model": "account.move",
                "view_mode": "form",
                "res_id": rec.leasing_invoice_id.id,
                "target": "current",
            }

        company = rec.env.company
        if not rec.leasing_partner_id:
            raise UserError(_("Leasing account is not defined."))
        if not company.invoice_journal_id:
            raise UserError(_("Please configure a Leasing Invoice Journal in settings."))
        if not company.leasing_product_id:
            raise UserError(_("Please configure a Leasing Product in settings."))

        inv_vals = {
            "partner_id": rec.leasing_partner_id.id,
            "move_type": "out_invoice",
            "journal_id": company.invoice_journal_id.id,
            "currency_id": rec.currency_id.id,
            "invoice_line_ids": [(0, 0, {
                "name": rec.name,
                "quantity": 1,
                "product_id": company.leasing_product_id.id,
                "price_unit": rec.amount,
            })],
        }
        invoice = rec.env["account.move"].create(inv_vals)

        journal_id = self._create_journal_entry()
        self._action_reconcile(journal_id)

        rec.write({
            'transfer_journal_id': journal_id.id,
            "leasing_invoice_id": invoice.id,
            "state": "done",
        })

        return {
            "name": _("Leasing Invoice"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "form",
            "res_id": invoice.id,
            "target": "current",
        }

    def _create_journal_entry(self):
        journal_entry_vals = {
            'journal_id': self.env.company.transfer_journal_id.id,
            'date': fields.Date.context_today(self),
            'leasing_request_id': self.id,
            'leasing_partner_id': self.partner_id.id,
            'leasing_invoice_id': self.leasing_invoice_id.id,
            'ref': self.name,
            'line_ids': [],
        }
        debit_line_vals = {
            'account_id': self.env.company.account_leasing_id.id,
            'partner_id': self.partner_id.id,
            'debit': self.amount,
            'credit': 0.0,
            'name': self.name,
        }
        credit_line_vals = {
            'account_id': self.partner_id.property_account_receivable_id.id,
            'partner_id': self.partner_id.id,
            'debit': 0.0,
            'credit': self.amount,
            'name': self.name,
        }
        journal_entry_vals['line_ids'].append((0, 0, debit_line_vals))
        journal_entry_vals['line_ids'].append((0, 0, credit_line_vals))
        move = self.env['account.move'].create(journal_entry_vals)
        move.action_post()
        return move

    def _action_reconcile(self, journal_id):
        ar_move_lines = self.env['account.move.line'].search([
            ('move_id', '=', journal_id.id),
            ('account_id', '=', self.invoice_id.partner_id.property_account_receivable_id.id)
        ])
        invoice_ar_move_lines = self.env['account.move.line'].search([
            ('move_id', '=', self.invoice_id.id),
            ('account_id', '=', self.invoice_id.partner_id.property_account_receivable_id.id)
        ])
        (ar_move_lines + invoice_ar_move_lines).reconcile()
        self.write({'is_reconcile': True})

    def _check_invoice_posted(self):
        if not self.invoice_id:
            raise UserError('No invoice is associated with this record.')
        if self.invoice_id.state != 'posted':
            raise UserError('The invoice must be in the posted state.')

    def _create_invoice_transfer(self):
        if not self.leasing_partner_id:
            raise UserError('Leasing account is not defined.')
        invoice_vals = {
            'partner_id': self.leasing_partner_id.id,
            'move_type': 'out_invoice',
            'journal_id': self.env.company.invoice_journal_id.id,
            'currency_id': self.currency_id.id,
            'leasing_request_id': self.id,
            'leasing_partner_id': self.leasing_partner_id.id,
            'invoice_line_ids': [(0, 0, {
                'name': self.name,
                'quantity': 1,
                'product_id': self.env.company.leasing_product_id.id,
                'price_unit': self.amount,
                'account_id': self.env.company.invoice_journal_id.default_account_id.id,
            })],
        }
        invoice = self.env['account.move'].create(invoice_vals)
        self.write({'leasing_invoice_id': invoice.id})
        return invoice
