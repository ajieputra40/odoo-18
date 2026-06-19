# -*- coding: utf-8 -*-

from odoo import Command
from odoo.tests import tagged
from odoo.exceptions import ValidationError, UserError

from . import test_common


@tagged("xpeng")
class TestLeasingRequest(test_common.TestCommon):

    def setUp(self):
        super().setUp()

        # Create Sale Order
        self.sale_order = self.create_sale_order(order_line=[
            (0, 0, {
                'product_id': self.leasing_product.id,
                'product_uom_qty': 1,
                'price_unit': 1000.0,
            })
        ])

        # Create Leasing Request using the helper method from the common setup
        self.leasing_request = self.create_leasing_request(self.sale_order)

        # Create invoice for Leasing Request
        self.invoice = self.create_invoice(self.leasing_request)
        self.leasing_request.invoice_id = self.invoice

    def test_create_leasing_request_auto_name(self):
        self.assertNotEqual(self.leasing_request.name, 'New')

    def test_check_negative_unit_price(self):
        with self.assertRaises(ValidationError):
            self.LeasingRequest.create({
                'leasing_partner_id': self.partner.id,
                'unit_price': -1.0,
                'down_payment_amount': 1000.0,
                'amount': 4000.0,
                'currency_id': self.currency.id,
                'partner_id': self.partner.id,
                'company_id': self.company.id,
            })

    def test_check_negative_down_payment(self):
        with self.assertRaises(ValidationError):
            self.LeasingRequest.create({
                'leasing_partner_id': self.partner.id,
                'unit_price': 5000.0,
                'down_payment_amount': -1000.0,
                'amount': 4000.0,
                'currency_id': self.currency.id,
                'partner_id': self.partner.id,
                'company_id': self.company.id,
            })

    def test_state_transitions(self):
        self.assertEqual(self.leasing_request.state, 'draft')
        self.leasing_request.button_to_approve()
        self.assertEqual(self.leasing_request.state, 'to_approve')
        self.leasing_request.button_approved()
        self.assertEqual(self.leasing_request.state, 'approved')
        self.leasing_request.button_rejected()
        self.assertEqual(self.leasing_request.state, 'rejected')
        self.leasing_request.button_draft()
        self.assertEqual(self.leasing_request.state, 'draft')

    def test_create_journal_entry(self):
        journal_entry = self.leasing_request._create_journal_entry()
        self.assertEqual(journal_entry.journal_id, self.transfer_journal)
        self.assertTrue(journal_entry.line_ids)
        debit_line = journal_entry.line_ids.filtered(lambda l: l.debit > 0)
        credit_line = journal_entry.line_ids.filtered(lambda l: l.credit > 0)
        self.assertEqual(sum(debit_line.mapped('debit')), self.leasing_request.amount)
        self.assertEqual(sum(credit_line.mapped('credit')), self.leasing_request.amount)

    def test_action_reconcile(self):
        # Create journal entry for reconciliation
        journal_entry = self.leasing_request._create_journal_entry()
        self.leasing_request.invoice_id.action_post()

        # Test reconcile action
        self.leasing_request._action_reconcile(journal_entry)
        self.assertTrue(self.leasing_request.is_reconcile)

    def test_check_invoice_posted(self):
        with self.assertRaises(UserError):
            self.leasing_request._check_invoice_posted()

        # Set invoice to posted and check again
        self.invoice.write({'state': 'posted'})
        self.leasing_request._check_invoice_posted()  # Should not raise any error

    def test_create_invoice_transfer(self):
        invoice = self.leasing_request._create_invoice_transfer()
        self.assertEqual(invoice.partner_id, self.leasing_request.leasing_partner_id)
        self.assertEqual(invoice.move_type, 'out_invoice')
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.invoice_line_ids.product_id, self.leasing_product)
        self.assertEqual(invoice.invoice_line_ids.price_unit, self.leasing_request.amount)
