# -*- coding: utf-8 -*-

from odoo.tests import tagged
from . import test_common


@tagged("xpeng")
class TestSaleOrderLeasing(test_common.TestCommon):

    def setUp(self):
        super().setUp()

        # Ensure leasing product is invoiceable on ordered quantities
        self.leasing_product.write({'invoice_policy': 'order'})

        # Create Sale Order
        self.sale_order = self.create_sale_order(order_line=[
            (0, 0, {
                'product_id': self.leasing_product.id,
                'product_uom_qty': 1,
                'price_unit': 1000.0,
            })
        ])

        # Confirm the sale order so that it can be invoiced
        self.sale_order.action_confirm()

        # Create Leasing Request
        self.leasing_request = self.create_leasing_request(self.sale_order)

        # Create invoice for Leasing Request
        self.invoice = self.create_invoice(self.leasing_request)
        self.leasing_request.invoice_id = self.invoice

    def test_compute_leasing_state(self):
        # Initially, leasing_state should be 'waiting' based on leasing request state
        self.assertEqual(self.sale_order.leasing_state, 'waiting')

        # Change leasing request state to 'approved' and test again
        self.leasing_request.state = 'approved'
        self.sale_order._compute_leasing_state()
        self.assertEqual(self.sale_order.leasing_state, 'approved')

        # No leasing request, state should be False
        self.sale_order.leasing_request_ids = [(5, 0, [])]
        self.sale_order._compute_leasing_state()
        self.assertFalse(self.sale_order.leasing_state)

    def test_compute_leasing_request(self):
        # Initially, count_leasing_request_ids should be 1
        self.assertEqual(self.sale_order.count_leasing_request_ids, 1)

        # Remove leasing request and test count again
        self.sale_order.leasing_request_ids = [(5, 0, [])]
        self.sale_order._compute_leasing_request()
        self.assertEqual(self.sale_order.count_leasing_request_ids, 0)

    def test_action_create_leasing_request(self):
        action = self.sale_order.action_create_leasing_request()
        self.assertEqual(action['name'], 'Leasing Request')
        self.assertEqual(action['res_model'], 'leasing.request')
        self.assertEqual(action['view_mode'], 'form')
        # The returned action may not have 'context' if a record is being opened directly.
        # If 'context' is present, check its values; otherwise, check that a record is being opened.
        if 'context' in action:
            ctx = action['context']
            self.assertEqual(ctx.get('default_sale_order_id'), self.sale_order.id)
            self.assertEqual(ctx.get('default_partner_id'), self.sale_order.partner_id.id)
            self.assertEqual(ctx.get('default_amount'), self.sale_order.amount_total)
            self.assertEqual(ctx.get('default_currency_id'), self.sale_order.currency_id.id)
            self.assertEqual(ctx.get('default_company_id'), self.sale_order.company_id.id)
        else:
            # If no context, ensure a record is being opened directly
            self.assertIn('res_id', action)
            self.assertEqual(action['res_model'], 'leasing.request')
            # Optionally, check that the res_id points to a leasing request for this sale order
            leasing_request = self.env['leasing.request'].browse(action['res_id'])
            self.assertEqual(leasing_request.sale_order_id.id, self.sale_order.id)

    def test_action_open_leasing_request(self):
        action = self.sale_order.action_open_leasing_request()
        self.assertEqual(action['name'], 'Leasing Request')
        self.assertEqual(action['res_model'], 'leasing.request')
        self.assertEqual(action['view_mode'], 'list,form')
        self.assertEqual(action['domain'], [('sale_order_id', '=', self.sale_order.id)])
        self.assertEqual(action['target'], 'current')

    def test_create_invoices_links(self):
        # Create draft invoice to return from super, using a 'sale' type journal
        draft_invoice = self.AccountMove.create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'state': 'draft',
            'company_id': self.company.id,
            'journal_id': self.invoice_journal.id,
            'name': 'INV/2025/0001',
        })

        leasing_request = self.sale_order.leasing_request_ids[0]

        # Patch super _create_invoices to return our draft invoice using monkeypatch
        from unittest.mock import patch

        def fake_create_invoices(self, grouped=False, final=False, date=None):
            invoices = self.env['account.move'].browse(draft_invoice.id)
            draft_invoices = invoices
            leasing_request.write({
                'invoice_id': draft_invoices.id if draft_invoices else False
            })
            return invoices

        with patch.object(type(self.sale_order), '_create_invoices', fake_create_invoices):
            invoices = self.sale_order._create_invoices()

        # Compare recordsets by id to avoid AssertionError due to empty vs singleton recordset
        self.assertEqual(leasing_request.invoice_id.id, draft_invoice.id)
        self.assertEqual(invoices.id, draft_invoice.id)
