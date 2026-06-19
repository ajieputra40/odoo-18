# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    partner_group_id = fields.Many2one(
        'partner.group',
        string="Partner Group"
    )
    allowed_partner_group_ids = fields.Many2many(
        'partner.group',
        'res_partner_allowed_partner_group_rel',
        'partner_id',
        'group_id',
        string='Allowed Partner Groups',
        compute='_compute_allowed_partner_group_ids'
    )

    @api.depends('company_id')
    def _compute_allowed_partner_group_ids(self):
        user = self.env.user
        allowed_ids = user.allowed_partner_group_ids.ids
        for partner in self:
            if allowed_ids:
                partner.allowed_partner_group_ids = allowed_ids
            elif user.has_group('ics_partner_group.group_partner_group_type_sales') and \
                    user.has_group('ics_partner_group.group_partner_group_type_purchase'):
                partner.allowed_partner_group_ids = self.env['partner.group'].search(
                    [('type', 'in', ['sales', 'purchase'])]).ids
            elif user.has_group('ics_partner_group.group_partner_group_type_sales'):
                partner.allowed_partner_group_ids = self.env['partner.group'].search(
                    [('type', '=', 'sales')]).ids
            elif user.has_group('ics_partner_group.group_partner_group_type_purchase'):
                partner.allowed_partner_group_ids = self.env['partner.group'].search(
                    [('type', '=', 'purchase')]).ids
            else:
                partner.allowed_partner_group_ids = []
