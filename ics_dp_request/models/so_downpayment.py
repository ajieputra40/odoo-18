# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class SoDownPayment(models.Model):
    _name = 'so.downpayment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Sales Order Downpayment'
    _order = 'create_date desc'

    name = fields.Char(
        string='Downpayment No.',
        readonly=True,
        copy=False,
        default="New"
    )
    journal_id = fields.Many2one(
        "account.journal",
        "Journal",
        required=True,
        domain=[("type", "in", ("bank", "cash"))],
    )
    sale_order_id = fields.Many2one(
        comodel_name='sale.order',
        string='SO No.',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        related='sale_order_id.partner_id',
        readonly=True
    )
    payment_type = fields.Selection(
        selection=[
            ('booking_fee', 'Booking Fee'),
            ('down_payment', 'Down Payment'),
        ],
        string='Payment Type',
        required=True,
        tracking=True,
        help="Select the type of payment for this record."
    )
    amount = fields.Monetary(
        string='Amount',
        currency_field='currency_id'
    )
    booking_fee_number_id = fields.Many2one(
        'so.downpayment',
        string='Booking Fee Number',
        domain="[('payment_type', '=', 'booking_fee'), ('sale_order_id', '=', sale_order_id), ('state', '!=', 'cancel')]"
    )
    amount_booking_fee = fields.Monetary(
        string='Amount Booking Fee',
        currency_field='currency_id',
        readonly=True,
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        related='sale_order_id.pricelist_id.currency_id',
        readonly=True
    )
    transfer_to_id = fields.Many2one(
        comodel_name='res.partner.bank',
        string='Transfer To',
    )
    transfer_from_id = fields.Many2one(
        comodel_name='res.bank',
        string='Transfer From',
    )
    transfer_name = fields.Char(
        string='Payment Name',
    )
    date = fields.Date(
        string='Payment Date',
    )
    attachment_file = fields.Binary(
        string='Payment Evidence',
        attachment=True,
        help='You can attach the files related to this downpayment here.',
    )
    attachment_name = fields.Char(string="Filename")
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("to_approve", "To be approved"),
            ("approved", "Approved"),
            ("done", "Done"),
            ("rejected", "Rejected"),
            ("cancel", "Cancelled"),
        ],
        default='draft',
        string='Status',
        tracking=True
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    account_payment_ids = fields.One2many(
        "account.payment", "dp_sale_id", string="Pay sale advanced", readonly=True
    )
    count_account_payment_ids = fields.Integer(
        compute="_compute_count_account_payment_ids")
    invoice_id = fields.Many2one(
        'account.move',
        'Invoice Ref.'
    )
    is_reconcile = fields.Boolean()
    is_required_transfer_to = fields.Boolean(
        compute='_compute_is_required_transfer_to',
        string='Is Required Transfer To'
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                sequence_code = 'so.downpayment.booking_fee' if vals.get('payment_type') == 'booking_fee' else 'so.downpayment'
                vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code) or '/'

            if vals.get('payment_type') == 'booking_fee':
                vals['booking_fee_number_id'] = False
                vals['amount_booking_fee'] = 0

        return super().create(vals_list)

    @api.depends('account_payment_ids')
    def _compute_count_account_payment_ids(self):
        for record in self:
            record.count_account_payment_ids = len(record.account_payment_ids)

    @api.depends('journal_id')
    def _compute_is_required_transfer_to(self):
        for record in self:
            record.is_required_transfer_to = record.journal_id.type != 'cash'

    @api.onchange('booking_fee_number_id', 'dp_amount')
    def _onchange_dp_fields(self):
        if self.payment_type == 'down_payment':
            bf_amount = self.booking_fee_number_id.amount if self.booking_fee_number_id else 0
            self.amount_booking_fee = bf_amount
            self.amount = bf_amount + self.amount

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'
        return True
    def button_draft(self):
        return self.write({"state": "draft"})

    def button_to_approve(self):
        return self.write({"state": "to_approve"})

    def button_approved(self):
        return self.write({"state": "approved"})

    def button_rejected(self):
        return self.write({"state": "rejected"})

    def action_register_payment(self, ctx=None):
        context = {
            'active_ids': self.ids,
        }
        if ctx:
            context.update(ctx)
        return {
            'name': _('Pay'),
            'res_model': 'dp.payment.register',
            'view_mode': 'form',
            'views': [[False, 'form']],
            'context': context,
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_open_payment(self):
        self.ensure_one()
        action = self.env.ref('account.action_account_payments').read()[0]
        action['domain'] = [('id', 'in', self.account_payment_ids.ids)]
        action['context'] = {}
        return action
