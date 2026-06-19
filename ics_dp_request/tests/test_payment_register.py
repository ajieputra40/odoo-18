# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from odoo import fields, _
from odoo.tests import tagged


@tagged("xpeng")
class TestDPPaymentRegister(TransactionCase):

    def setUp(self):
        super().setUp()
        self.DPPaymentRegister = self.env['dp.payment.register']
        self.SoDownPayment = self.env['so.downpayment']
        self.AccountPayment = self.env['account.payment']

        self.journal = self.env['account.journal'].create({
            'name': 'Test Bank Journal',
            'type': 'bank',
        })
        self.partner = self.env['res.partner'].create({'name': 'Test Partner'})
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'pricelist_id': self.env['product.pricelist'].search([], limit=1).id,
        })
        self.downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 500.0,
        })

    def test_default_get_populates_fields(self):
        ctx = {'active_ids': [self.downpayment.id]}
        defaults = self.DPPaymentRegister.with_context(ctx).default_get(['order_id', 'amount_total', 'currency_id', 'journal_id', 'memo', 'destination_account_id'])
        self.assertEqual(defaults['order_id'], self.sale_order.id)
        self.assertEqual(defaults['amount_total'], self.downpayment.amount)
        self.assertEqual(defaults['journal_id'], self.journal.id)
        self.assertTrue('memo' in defaults)

    def test_check_amount_validation_positive(self):
        dp_pay = self.DPPaymentRegister.new({
            'order_id': self.sale_order.id,
            'journal_id': self.journal.id,
            'amount_total': 0,
            'date': fields.Date.today(),
        })
        with self.assertRaises(ValidationError):
            dp_pay.check_amount()

        dp_pay.amount_total = -100
        with self.assertRaises(ValidationError):
            dp_pay.check_amount()

        dp_pay.amount_total = 100
        # Should not raise
        dp_pay.check_amount()

    def test_onchange_date_sets_currency_amount(self):
        dp_pay = self.DPPaymentRegister.new({
            'order_id': self.sale_order.id,
            'journal_id': self.journal.id,
            'amount_total': 1000,
            'currency_id': self.downpayment.currency_id.id,
            'date': fields.Date.today(),
        })
        dp_pay._compute_get_journal_currency()
        dp_pay.onchange_date()
        self.assertTrue(dp_pay.currency_amount >= 0)

    def test_prepare_payment_vals_raises_error_on_negative_amount(self):
        dp_pay = self.DPPaymentRegister.new({
            'order_id': self.sale_order.id,
            'journal_id': self.journal.id,
            'amount_total': -100,
            'payment_type': 'inbound',
            'memo': 'Test memo',
            'date': fields.Date.today(),
        })
        with self.assertRaises(UserError):
            dp_pay._prepare_payment_vals(self.downpayment)

    def test_make_advance_payment_creates_and_posts_payment(self):
        ctx = {'active_ids': [self.downpayment.id]}
        dp_pay = self.DPPaymentRegister.with_context(ctx).create({
            'order_id': self.sale_order.id,
            'journal_id': self.journal.id,
            'amount_total': 500,
            'payment_type': 'inbound',
            'date': fields.Date.today(),
        })
        # Mock payment action_post to avoid side effects
        from unittest.mock import patch

        def mock_action_post(self):
            self.state = 'paid'

        patcher = patch.object(type(self.AccountPayment), 'action_post', mock_action_post)
        patcher.start()
        self.addCleanup(patcher.stop)

        result = dp_pay.make_advance_payment()
        self.assertEqual(result.get('type'), 'ir.actions.act_window_close')

        # The downpayment should now be linked with payment and state updated
        downpayment = self.SoDownPayment.browse(self.downpayment.id)
        self.assertEqual(downpayment.state, 'done')
        self.assertTrue(len(downpayment.account_payment_ids) > 0)
