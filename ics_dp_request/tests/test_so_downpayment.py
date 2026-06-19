# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo import _
from odoo.tests import tagged


@tagged("xpeng")
class TestSoDownPayment(TransactionCase):

    def setUp(self):
        super().setUp()
        self.SoDownPayment = self.env['so.downpayment']
        self.DPPaymentRegister = self.env['dp.payment.register']
        self.AccountPayment = self.env['account.payment']
        self.user = self.env.user
        self.company = self.env.company

        # Setup related records needed for fields and constraints
        self.journal = self.env['account.journal'].create({
            'name': 'Test Bank Journal',
            'type': 'bank',
        })
        self.partner = self.env['res.partner'].create({'name': 'Test Partner'})
        self.currency = self.env['res.currency'].search([], limit=1)
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'pricelist_id': self.env['product.pricelist'].search([], limit=1).id,
        })

    def test_create_so_downpayment_auto_name_and_signature(self):
        # create without name and signature, should auto assign
        downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 1000.0,
        })
        self.assertNotEqual(downpayment.name, 'New')
        self.assertEqual(downpayment.signature, self.user.sign_signature)

    def test_compute_count_account_payment_ids(self):
        downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 1000.0,
        })
        # Initially no payments
        self.assertEqual(downpayment.count_account_payment_ids, 0)

        # Create a linked payment and assign it to downpayment
        payment = self.AccountPayment.create({
            'payment_type': 'inbound',
            'partner_id': self.partner.id,
            'amount': 1000.0,
            'journal_id': self.journal.id,
            'dp_sale_id': downpayment.id,
        })
        downpayment.account_payment_ids = payment
        downpayment._compute_count_account_payment_ids()
        self.assertEqual(downpayment.count_account_payment_ids, 1)

    def test_button_state_transitions(self):
        downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 1000.0,
        })
        downpayment.button_to_approve()
        self.assertEqual(downpayment.state, 'to_approve')
        downpayment.button_approved()
        self.assertEqual(downpayment.state, 'approved')
        downpayment.button_rejected()
        self.assertEqual(downpayment.state, 'rejected')
        downpayment.button_draft()
        self.assertEqual(downpayment.state, 'draft')

    def test_action_register_payment_context(self):
        downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 1000.0,
        })
        action = downpayment.action_register_payment()
        self.assertEqual(action['res_model'], 'dp.payment.register')
        self.assertIn('context', action)
        self.assertIn('active_ids', action['context'])
        self.assertIn(downpayment.id, action['context']['active_ids'])

    def test_action_open_payment_returns_correct_action(self):
        downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'sale_order_id': self.sale_order.id,
            'amount': 1000.0,
        })
        payment = self.AccountPayment.create({
            'payment_type': 'inbound',
            'partner_id': self.partner.id,
            'amount': 1000.0,
            'journal_id': self.journal.id,
            'dp_sale_id': downpayment.id,
        })
        downpayment.account_payment_ids = payment
        action = downpayment.action_open_payment()
        self.assertIn('domain', action)
        self.assertEqual(action['domain'], [('id', 'in', downpayment.account_payment_ids.ids)])
