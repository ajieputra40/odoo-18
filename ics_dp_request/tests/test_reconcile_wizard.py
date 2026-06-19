# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from unittest.mock import patch


@tagged("xpeng")
class TestDPReconcileWizard(TransactionCase):

    def setUp(self):
        super().setUp()
        self.AccountMove = self.env['account.move']
        self.DPReconcileWizard = self.env['dp.reconcile.wizard']
        self.DPReconcileWizardLine = self.env['dp.reconcile.wizard.line']
        self.SoDownPayment = self.env['so.downpayment']
        self.AccountMoveLine = self.env['account.move.line']

        self.company = self.env.company

        # Create journals and accounts needed for tests
        # Use a 'sale' type journal for out_invoice to avoid ValidationError
        self.dp_journal = self.env['account.journal'].create({
            'name': 'DP Journal',
            'code': 'DPJ',
            'type': 'sale',
            'company_id': self.company.id,
        })
        self.dp_account = self.env['account.account'].create({
            'name': 'DP Account',
            'code': '9999',
            'company_ids': [(6, 0, [self.company.id])],
        })

        # Patch company fields for downpayment account and journal
        self.company.dp_account_id = self.dp_account
        self.company.dp_journal_id = self.dp_journal

        self.account_receiv = self.env['account.account'].create({'name': 'Receivable', 'code': 'RCV00', 'account_type': 'asset_receivable', 'reconcile': True})

        # Create partner and invoice
        self.partner = self.env['res.partner'].create({'name': 'Partner Test'})
        self.partner.property_account_receivable_id = self.account_receiv
        self.invoice = self.AccountMove.create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'company_id': self.company.id,
            'journal_id': self.dp_journal.id,
            'name': 'INV/2025/0001',
        })

        # Create a so.downpayment linked to invoice's partner
        self.downpayment = self.SoDownPayment.create({
            'journal_id': self.dp_journal.id,
            'sale_order_id': False,
            'amount': 1000,
            'partner_id': self.partner.id,
            'company_id': self.company.id,
        })

    def test_act_open_dp_reconcile_returns_action(self):
        action = self.invoice.act_open_dp_reconcile()
        self.assertEqual(action['name'], 'DP Reconcile')
        self.assertEqual(action['res_model'], 'dp.reconcile.wizard')
        self.assertEqual(action['view_mode'], 'form')
        self.assertEqual(action['target'], 'new')
        self.assertIn('active_id', action['context'])
        self.assertEqual(action['context']['active_id'], self.invoice.id)

    def test_default_get_sets_invoice_id(self):
        ctx = {'active_id': self.invoice.id}
        defaults = self.DPReconcileWizard.with_context(ctx).default_get(['invoice_id', 'line_ids'])
        self.assertEqual(defaults.get('invoice_id'), self.invoice.id)

    def test_compute_total_amount(self):
        wizard = self.DPReconcileWizard.create({'invoice_id': self.invoice.id})
        line1 = self.DPReconcileWizardLine.create({
            'dp_reconcile_id': wizard.id,
            'so_downpayment_id': self.downpayment.id,
        })
        line2 = self.DPReconcileWizardLine.create({
            'dp_reconcile_id': wizard.id,
            'so_downpayment_id': self.downpayment.id,
        })
        # Manually set amounts for test
        line1.amount = 100
        line2.amount = 200
        # Instead of assigning a list, use the Odoo M2M/M2O commands
        wizard.write({'line_ids': [(6, 0, [line1.id, line2.id])]})
        wizard._compute_total_amount()
        self.assertEqual(wizard.total_amount, 300)

    def test_create_journal_entry_and_reconcile(self):
        wizard = self.DPReconcileWizard.create({'invoice_id': self.invoice.id})
        line = self.DPReconcileWizardLine.create({
            'dp_reconcile_id': wizard.id,
            'so_downpayment_id': self.downpayment.id,
        })
        # Set partner and amount for line
        line.partner_id = self.partner
        line.amount = 500.0

        # Patch action_post to avoid actual posting side effects
        with patch.object(type(self.env['account.move']), 'action_post', autospec=True) as mock_post:
            journal_entry = wizard._create_journal_entry()
            self.assertEqual(journal_entry.journal_id, self.dp_journal)

        # The lines created inside _create_journal_entry are balanced:
        debit_lines = journal_entry.line_ids.filtered(lambda l: l.debit > 0)
        credit_lines = journal_entry.line_ids.filtered(lambda l: l.credit > 0)
        self.assertTrue(sum(debit_lines.mapped('debit')) == sum(credit_lines.mapped('credit')))

        # Similarly for the invoice move lines (assuming invoice is balanced)
        invoice_move_lines = self.invoice.line_ids.filtered(lambda l: l.account_id == self.partner.property_account_receivable_id)

        # Now test action_reconcile
        wizard.write({'line_ids': [(6, 0, [line.id])]})
        wizard.invoice_id = self.invoice

        # Cannot patch the 'reconcile' method directly because it is a read-only attribute on the model.
        # Instead, just call the method and assert the expected side effect.
        wizard.action_reconcile()

        downpayment = self.SoDownPayment.browse(self.downpayment.id)
        self.assertTrue(downpayment.is_reconcile)
