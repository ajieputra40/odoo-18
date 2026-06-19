# -*- coding: utf-8 -*-

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("xpeng")
class TestAccountPaymentDpSale(TransactionCase):

    def setUp(self):
        super().setUp()
        self.AccountPayment = self.env['account.payment']
        self.SoDownPayment = self.env['so.downpayment']
        self.company = self.env.company

        # Setup dp_account_id on company (needed for destination_account_id)
        dp_account = self.env['account.account'].search([], limit=1)
        if not dp_account:
            dp_account = self.env['account.account'].create({
                'name': 'DP Account',
                'code': '9999',
                'company_ids': [(6, 0, [self.company.id])],
            })
        self.company.dp_account_id = dp_account

        # Create journal needed for payment
        self.journal = self.env['account.journal'].create({
            'name': 'Test Journal',
            'type': 'bank',
            'company_id': self.company.id,
        })

        # Create partner for payment
        self.partner = self.env['res.partner'].create({'name': 'Test Partner'})

        # Create a so.downpayment record for linking
        self.downpayment = self.SoDownPayment.create({
            'journal_id': self.journal.id,
            'amount': 500.0,
            'partner_id': self.partner.id,
            'company_id': self.company.id,
        })

    def test_dp_sale_id_field_and_compute_destination_account_id(self):
        payment = self.AccountPayment.create({
            'payment_type': 'inbound',
            'partner_type': 'customer',
            'partner_id': self.partner.id,
            'journal_id': self.journal.id,
            'amount': 100.0,
            'dp_sale_id': self.downpayment.id,
        })
        # Force compute method to run
        payment._compute_destination_account_id()

        # Assert dp_sale_id is correctly set
        self.assertEqual(payment.dp_sale_id, self.downpayment)

        # Assert destination_account_id is company's dp_account_id id
        self.assertEqual(payment.destination_account_id.id, self.company.dp_account_id.id)

        # Now test payment without dp_sale_id to check normal compute works
        payment2 = self.AccountPayment.create({
            'payment_type': 'inbound',
            'partner_type': 'customer',
            'partner_id': self.partner.id,
            'journal_id': self.journal.id,
            'amount': 50.0,
        })
        payment2._compute_destination_account_id()

        # destination_account_id should NOT be the dp_account_id because dp_sale_id is empty
        self.assertNotEqual(payment2.destination_account_id.id, self.company.dp_account_id.id)
