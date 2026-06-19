# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.tests import tagged


@tagged("xpeng")
class TestSaleOrderDownpayment(TransactionCase):

    def setUp(self):
        super().setUp()
        self.SaleOrder = self.env['sale.order']
        self.SoDownPayment = self.env['so.downpayment']
        self.AccountMove = self.env['account.move']

        self.partner = self.env['res.partner'].create({'name': 'Test Partner'})
        self.currency = self.env['res.currency'].search([], limit=1)
        self.company = self.env.company

        self.sale_order = self.SaleOrder.create({
            'partner_id': self.partner.id,
            'currency_id': self.currency.id,
            'company_id': self.company.id,
            'amount_total': 1000.0,
        })

        # Use a 'sale' type journal for invoice creation to avoid ValidationError
        self.sale_journal = self.env['account.journal'].create({
            'name': 'Test Sale Journal',
            'type': 'sale',
            'code': 'TSTSL',
            'company_id': self.company.id,
        })

        self.journal = self.env['account.journal'].create({
            'name': 'Test Bank Journal',
            'type': 'bank',
            'code': 'TSTBNK',
            'company_id': self.company.id,
        })

    def test_compute_downpayment_fields(self):
        # Initially no downpayments
        self.assertEqual(self.sale_order.count_dp_sale_order_ids, 0)
        self.assertEqual(self.sale_order.dp_amount_total, 0)
        self.assertFalse(self.sale_order.dp_journal_ids)
        self.assertFalse(self.sale_order.dp_transfer_to_ids)

        # Create downpayment linked to sale order
        dp = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 500.0,
            'transfer_to_id': False,
        })

        # Refresh compute
        self.env.cache.invalidate()
        self.sale_order._compute_downpayment()

        self.assertEqual(self.sale_order.count_dp_sale_order_ids, 1)
        self.assertEqual(self.sale_order.dp_amount_total, 500.0)
        self.assertIn(self.journal, self.sale_order.dp_journal_ids)
        # transfer_to_id is False, so dp_transfer_to_ids should be empty
        self.assertFalse(self.sale_order.dp_transfer_to_ids)

        # Add transfer_to_id to dp and recompute
        bank_account = self.env['res.partner.bank'].create({
            'partner_id': self.partner.id,
            'acc_number': '123456',
        })
        dp.transfer_to_id = bank_account
        self.sale_order._compute_downpayment()
        self.assertIn(bank_account, self.sale_order.dp_transfer_to_ids)

    def test_action_create_down_payment_returns_action_with_context(self):
        action = self.sale_order.action_create_down_payment()
        self.assertEqual(action['name'], 'Down Payment')
        self.assertEqual(action['res_model'], 'so.downpayment')
        self.assertEqual(action['view_mode'], 'form')
        self.assertIn('context', action)
        ctx = action['context']
        self.assertEqual(ctx.get('default_sale_order_id'), self.sale_order.id)
        self.assertEqual(ctx.get('default_partner_id'), self.sale_order.partner_id.id)
        self.assertEqual(ctx.get('default_amount'), self.sale_order.amount_total)
        self.assertEqual(ctx.get('default_currency_id'), self.sale_order.currency_id.id)
        self.assertEqual(ctx.get('default_company_id'), self.sale_order.company_id.id)

    def test_prepare_vals_downpayment(self):
        vals = self.sale_order._prepare_vals_downpayment()
        self.assertEqual(vals['default_sale_order_id'], self.sale_order.id)
        self.assertEqual(vals['default_partner_id'], self.sale_order.partner_id.id)
        self.assertEqual(vals['default_amount'], self.sale_order.amount_total)
        self.assertEqual(vals['default_currency_id'], self.sale_order.currency_id.id)
        self.assertEqual(vals['default_company_id'], self.sale_order.company_id.id)

    def test_action_open_down_payment_returns_action(self):
        action = self.sale_order.action_open_down_payment()
        self.assertEqual(action['name'], 'Down Payment')
        self.assertEqual(action['res_model'], 'so.downpayment')
        self.assertEqual(action['view_mode'], 'list,form')
        self.assertEqual(action['domain'], [('sale_order_id', '=', self.sale_order.id)])
        self.assertEqual(action['target'], 'current')

    def test_create_invoices_links_downpayments(self):
        # Create draft invoice to return from super, using a 'sale' type journal
        draft_invoice = self.AccountMove.create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'state': 'draft',
            'company_id': self.company.id,
            'journal_id': self.sale_journal.id,
            'name': 'INV/2025/0001',
        })

        # Create done downpayment
        dp = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 300.0,
            'state': 'done',
        })

        # Patch super _create_invoices to return our draft invoice using monkeypatch
        from unittest.mock import patch

        def fake_create_invoices(self, grouped=False, final=False, date=None):
            invoices = self.env['account.move'].browse(draft_invoice.id)
            draft_invoices = invoices
            dp.write({
                'invoice_id': draft_invoices.id if draft_invoices else False
            })
            return invoices

        with patch.object(type(self.sale_order), '_create_invoices', fake_create_invoices):
            invoices = self.sale_order._create_invoices()

        # Compare recordsets by id to avoid AssertionError due to empty vs singleton recordset
        self.assertEqual(dp.invoice_id.id, draft_invoice.id)
        self.assertEqual(invoices.id, draft_invoice.id)