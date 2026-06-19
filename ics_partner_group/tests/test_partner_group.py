# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase
from odoo.tests import tagged


@tagged("xpeng")
class TestPartnerGroup(TransactionCase):
    def setUp(self):
        super().setUp()
        # Create partner groups
        PartnerGroup = self.env['partner.group']
        self.group_sales = PartnerGroup.create({'name': 'Sales Group', 'type': 'sales'})
        self.group_purchase = PartnerGroup.create({'name': 'Purchase Group', 'type': 'purchase'})
        # Create user group records
        self.SaleGroup = self.env.ref('ics_partner_group.group_partner_group_type_sales')
        self.PurchaseGroup = self.env.ref('ics_partner_group.group_partner_group_type_purchase')

    def test_user_allowed_groups_none(self):
        """
        A user with no partner permissions should see no allowed groups
        and is_show_partner_group_ids should be True, clearing any partner_group_ids.
        """
        user = self.env['res.users'].create({
            'name': 'User No Group',
            'login': 'nogroup',
        })
        # Ensure no groups or partner groups
        user.partner_group_ids = [(5, 0, 0)]
        user.groups_id = [(5, 0, 0)]

        # Compute fields
        allowed = user.allowed_partner_group_ids
        self.assertFalse(allowed, "User without any group should have no allowed_partner_group_ids")
        self.assertTrue(user.is_show_partner_group_ids, "is_show_partner_group_ids should be True when no groups assigned")
        self.assertFalse(user.partner_group_ids, "partner_group_ids should be cleared when no permissions")

    def test_user_allowed_groups_sales(self):
        """
        A user with only the Sales security group should see only sales-type partner groups.
        """
        user = self.env['res.users'].create({
            'name': 'User Sales',
            'login': 'sales',
        })
        # Assign Sales security group
        user.groups_id = [(4, self.SaleGroup.id)]

        # Compute fields
        allowed_ids = user.allowed_partner_group_ids.ids
        expected_sales_ids = self.env['partner.group'].search([('type', '=', 'sales')]).ids
        self.assertEqual(set(allowed_ids), set(expected_sales_ids),
                         "Sales user should only have sales partner groups in allowed_partner_group_ids")
        self.assertFalse(user.is_show_partner_group_ids,
                         "is_show_partner_group_ids should be False for a Sales user")

    def test_user_allowed_groups_purchase(self):
        """
        A user with only the Purchase security group should see only purchase-type partner groups.
        """
        user = self.env['res.users'].create({
            'name': 'User Purchase',
            'login': 'purchase',
        })
        # Assign Purchase security group
        user.groups_id = [(4, self.PurchaseGroup.id)]

        # Compute fields
        allowed_ids = user.allowed_partner_group_ids.ids
        expected_purchase_ids = self.env['partner.group'].search([('type', '=', 'purchase')]).ids
        self.assertEqual(set(allowed_ids), set(expected_purchase_ids),
                         "Purchase user should only have purchase partner groups in allowed_partner_group_ids")
        self.assertFalse(user.is_show_partner_group_ids,
                         "is_show_partner_group_ids should be False for a Purchase user")

    def test_user_allowed_groups_both(self):
        """
        A user with both Sales and Purchase security groups should see both types.
        """
        user = self.env['res.users'].create({
            'name': 'User Both',
            'login': 'both',
        })
        # Assign both Sales and Purchase security groups
        user.groups_id = [(4, self.SaleGroup.id), (4, self.PurchaseGroup.id)]

        # Compute fields
        allowed_ids = user.allowed_partner_group_ids.ids
        expected_both_ids = self.env['partner.group'].search([('type', 'in', ['sales', 'purchase'])]).ids
        self.assertEqual(set(allowed_ids), set(expected_both_ids),
                         "User with both Sales and Purchase should have all relevant partner groups")
        self.assertFalse(user.is_show_partner_group_ids,
                         "is_show_partner_group_ids should be False when both groups are assigned")

    def test_partner_allowed_groups(self):
        """
        Validate that res.partner allowed_partner_group_ids mirror the current user's permissions.
        """
        self.env.user.groups_id = [(4, self.SaleGroup.id)]

        Partner = self.env['res.partner']
        partner = Partner.create({'name': 'Test Partner'})
        partner._compute_allowed_partner_group_ids()

        # Compute allowed groups on partner
        allowed_ids = partner.allowed_partner_group_ids.ids
        expected_ids = self.env['partner.group'].search([('type', '=', 'sales')]).ids
        self.assertEqual(set(allowed_ids), set(expected_ids),
                         "res.partner.allowed_partner_group_ids should match the user's sales group permissions")
