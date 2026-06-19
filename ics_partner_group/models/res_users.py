# -*- coding: utf-8 -*-

from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    partner_group_ids = fields.Many2many(
        'partner.group',
        'res_user_partner_group_rel',
        'partner_group_id',
        'user_id',
        string='Allowed Partner Group'
    )
    allowed_partner_group_ids = fields.Many2many(
        'partner.group',
        'res_user_allowed_partner_group_rel',
        'partner_group_id',
        'user_id',
        string='Allowed Partner Groups',
        compute='_compute_allowed_partner_group_ids'
    )
    is_show_partner_group_ids = fields.Boolean(
        compute="_compute_allowed_partner_group_ids")

    def _compute_allowed_partner_group_ids(self):
        sales_group = 'ics_partner_group.group_partner_group_type_sales'
        purchase_group = 'ics_partner_group.group_partner_group_type_purchase'

        sales = self.env['partner.group'].search([('type', '=', 'sales')]).ids
        purchase = self.env['partner.group'].search([('type', '=', 'purchase')]).ids
        sales_purchase = self.env['partner.group'].search([('type', 'in', ['sales', 'purchase'])]).ids

        for user in self:
            if user.has_group(sales_group) and user.has_group(purchase_group):
                user.allowed_partner_group_ids = sales_purchase
                user.is_show_partner_group_ids = False
            elif user.has_group(sales_group):
                user.allowed_partner_group_ids = sales
                user.is_show_partner_group_ids = False
            elif user.has_group(purchase_group):
                user.allowed_partner_group_ids = purchase
                user.is_show_partner_group_ids = False
            else:
                user.allowed_partner_group_ids = []
                user.is_show_partner_group_ids = True
                user.partner_group_ids = []
