# -*- coding: utf-8 -*-

from odoo import models, fields, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    is_under_warranty = fields.Boolean()
    warranty_amount = fields.Monetary(
        string='Warranty Amount',
        currency_field='currency_id'
    )

    def action_post(self):
        res = super().action_post()
        if self.is_under_warranty:
            self._create_warranty_entry_payment()
        return res

    def _get_warranty_debit_account(self):
        """
        return the debit account (e.g., Warranty Liability).
        """
        self.ensure_one()
        account = self.company_id.warranty_liabilities_account_id
        if not account:
            raise UserError(_("Please configure a debit (Liability) account for warranty postings (e.g., on the Settings)."))
        return account

    def _get_warranty_credit_account(self):
        """
        return the credit account (e.g., Partner AR).
        """
        self.ensure_one()
        account = self.partner_id.property_account_receivable_id
        if not account:
            raise UserError(_("Please configure a Partner AR account for warranty postings (e.g., on the Master Partner)."))
        return account

    def _get_warranty_journal(self):
        """
        return the Journal for warranty.
        """
        journal = self.company_id.warranty_journal_id
        if not journal:
            journal = self.env['account.journal'].search([
                ('type', '=', 'general'),
                ('company_id', '=', self.company_id.id)
            ], limit=1)
        if not journal:
            raise UserError(_("No General Journal found for company %s.") % (self.company_id.display_name,))
        return journal

    def _prepare_warranty_move_vals(self):
        """
        Build an account.move vals dict for this warranty.
        - Amount is the sum of component lines: component_id >> warranty_cost
        - accounts and journal get from res.config.settings
        """
        self.ensure_one()

        amount = self.warranty_amount
        debit_account = self._get_warranty_debit_account()
        credit_account = self._get_warranty_credit_account()
        journal = self._get_warranty_journal()

        date = self.invoice_date or fields.Date.context_today(self)

        debit_line = {
            'name': _('Warranty: %s') % (self.name or ''),
            'account_id': debit_account.id,
            'partner_id': self.partner_id.id,
            'debit': amount,
            'credit': 0.0,
        }
        credit_line = {
            'name': _('Warranty: %s') % (self.name or ''),
            'account_id': credit_account.id,
            'partner_id': self.partner_id.id,
            'debit': 0.0,
            'credit': amount,
        }

        vals = {
            'move_type': 'entry',
            'date': date,
            'ref': _('Warranty %s - %s') % (self.name or '', self.ref or ''),
            'journal_id': journal.id,
            'company_id': self.company_id.id,
            'line_ids': [(0, 0, debit_line), (0, 0, credit_line)],
        }
        return vals

    def _create_warranty_entry_payment(self):
        """
        Create & post the move; store link on the warranty.
        """
        for rec in self:
            vals = rec._prepare_warranty_move_vals()
            adj_move  = self.env['account.move'].with_context(default_journal_id=vals.get('journal_id')).create(vals)
            # Post immediately; adjust if your flow wants it left in draft.
            adj_move .action_post()

            # ---- Reconciliation ----
            # 1) Warranty move AR credit line (the one we just created)
            ar_account = rec._get_warranty_credit_account()
            adj_ar_lines = adj_move.line_ids.filtered(
                lambda l: l.account_id == ar_account
                and l.partner_id == rec.partner_id
                and not l.reconciled
                and l.credit > 0
            )
            if not adj_ar_lines:
                # Nothing to reconcile; skip
                continue

            # 2) Invoice AR debit lines (can be multiple due to terms/splits)
            inv_ar_lines = rec.line_ids.filtered(
                lambda l: l.account_id == ar_account
                and l.partner_id == rec.partner_id
                and not l.reconciled
                and l.debit > 0
            )
            if not inv_ar_lines:
                # No open AR on the invoice; leave entry posted and unreconciled
                continue

            # Reconcile: Odoo supports multi-line (partial) reconciliation out of the box.
            # If the totals don't net to zero, a partial reconcile will be created.
            (inv_ar_lines | adj_ar_lines).reconcile()

        return True
