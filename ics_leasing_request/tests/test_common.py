# -*- coding: utf-8 -*-
from odoo import Command
from odoo.tests.common import TransactionCase


class TestCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.partner = cls.env['res.partner'].create({'name': 'Test Partner'})
        cls.currency = cls.env['res.currency'].search([], limit=1)
        cls.company = cls.env.company
        cls.LeasingRequest = cls.env['leasing.request']
        cls.AccountMove = cls.env['account.move']

        # Create required accounts and journals
        cls.account_receiv = cls.env['account.account'].create({'name': 'Receivable', 'code': 'RCV00', 'account_type': 'asset_receivable', 'reconcile': True})
        cls.partner.property_account_receivable_id = cls.account_receiv

        cls.transfer_journal = cls.env['account.journal'].create({
            'name': 'Transfer Journal',
            'code': 'TRFLEASING',
            'type': 'general',
            'company_id': cls.company.id,
        })
        cls.account_leasing = cls.env['account.account'].create({
            'name': 'Leasing Account',
            'code': '9998',
            'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.default_account = cls.env['account.account'].create({
            'name': 'Default Sales Account',
            'code': 'SALES999',
            'account_type': 'income',
            'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.invoice_journal = cls.env['account.journal'].create({
            'name': 'Invoice Journal',
            'code': 'INVLEASING',
            'type': 'sale',
            'company_id': cls.company.id,
            'default_account_id': cls.default_account.id,
        })
        cls.leasing_product = cls.env['product.product'].create({
            'name': 'Leasing Product',
            'type': 'service',
            'default_code': 'LP01',
            'lst_price': 1000.0,
            'company_id': cls.company.id,
        })

        # Patch the company with default fields
        cls.company.transfer_journal_id = cls.transfer_journal
        cls.company.account_leasing_id = cls.account_leasing
        cls.company.invoice_journal_id = cls.invoice_journal
        cls.company.leasing_product_id = cls.leasing_product

    @classmethod
    def create_sale_order(cls, **kwargs):
        """Helper function to create SaleOrder for tests."""
        return cls.env['sale.order'].create({
            'partner_id': cls.partner.id,
            'currency_id': cls.currency.id,
            'company_id': cls.company.id,
            'amount_total': 5000.0,
            **kwargs
        })

    @classmethod
    def create_leasing_request(cls, sale_order, **kwargs):
        """Helper function to create LeasingRequest for tests."""
        return cls.env['leasing.request'].create({
            'sale_order_id': sale_order.id,
            'partner_id': cls.partner.id,
            'leasing_partner_id': cls.partner.id,
            'unit_price': 5000.0,
            'down_payment_amount': 1000.0,
            'amount': 4000.0,
            'currency_id': cls.currency.id,
            'company_id': cls.company.id,
            **kwargs
        })

    @classmethod
    def create_invoice(cls, leasing_request, **kwargs):
        """Helper function to create invoice linked to leasing request."""
        return cls.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': leasing_request.partner_id.id,
            'invoice_date': '2023-09-30',
            'journal_id': cls.invoice_journal.id,
            'line_ids': [Command.create({'price_unit': leasing_request.amount})],
            **kwargs
        })
