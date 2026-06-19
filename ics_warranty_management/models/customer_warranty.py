# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class CustomerWarranty(models.Model):
    _name = 'customer.warranty'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Customer Warranty'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(
        string   = _('Warranty No.'),
        readonly = True,
        copy     = False,
    )
    group_id = fields.Many2one(
        'warranty.group',
        string   = _('Warranty Group'),
    )
    product_tmpl_id = fields.Many2one(
        'product.template',
        string   = _('Product'),
        required = True,
    )
    product_id = fields.Many2one(
        'product.product',
        string = _('Variant'),
    )
    lot_id = fields.Many2one(
        'stock.lot',
        string = _('Serial Number'),
        required = True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string   = _('Customer'),
        required = True,
    )
    sale_id = fields.Many2one(
        'sale.order',
        string   = _('Sale Order'),
        required = True,
    )
    create_date = fields.Datetime(
        string   = _('Created On'),
        readonly = True,
    )
    create_uid = fields.Many2one(
        'res.users',
        string   = _('Created By'),
        readonly = True,
    )
    start_date = fields.Date(
        string   = _('Start Date'),
        required = True,
        default  = fields.Date.context_today,
    )
    end_date = fields.Date(
        string   = _('End Date'),
        compute  = '_compute_end_date',
        store    = True,
        readonly = True,
    )
    company_id = fields.Many2one(
        'res.company',
        string   = _('Company'),
        default  = lambda self: self.env.company.id,
        index    = True,
        readonly = True,
    )
    component_line_ids = fields.One2many(
        'warranty.claim.request',
        'warranty_id',
        string = _('Warranty Component'),
        readonly = True,
    )
    state = fields.Selection(
        selection = [
            ('draft', _('Draft')),
            ('in_progress', _('In Progress')),
            ('done', _('Done')),
            ('cancel', _('Cancelled')),
        ],
        string   = _('Status'),
        default  = 'draft',
        readonly = True,
        tracking = True,
    )
    journal_move_id = fields.Many2one(
        'account.move',
        string=_('Journal Entry'),
        readonly=True,
        copy=False,
    )
    invoice_id = fields.Many2one(
        'account.move',
        string=_('Invoice'),
        readonly=True,
        copy=False,
    )

    # ----------------- COMPUTES -----------------

    @api.depends('component_line_ids.end_date')
    def _compute_end_date(self):
        for rec in self:
            component_end_dates = [d for d in rec.component_line_ids.mapped('end_date') if d]
            rec.end_date = max(component_end_dates) if component_end_dates else False

    # ----------------- ACTIONS -----------------

    def action_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                if not rec.name:
                    rec.name = self.env['ir.sequence'].next_by_code('customer.warranty')
                # populate components from selected group
                rec._populate_components_from_group()
                rec._ensure_active_claim_request()

                # create & post the journal entry
                rec._create_warranty_move()

                rec.state = 'in_progress'
            elif rec.state == 'cancel':
                # optionally re-activate
                rec._ensure_active_claim_request()
                rec.state = 'in_progress'

            # reactivate related claim requests that were cancelled
            self.component_line_ids.action_active_warranty()
        return True

    def action_cancel(self):
        """
        TODO: Jika klik button di Status = In Progress maka akan cancel warranty journal entry
        """
        for rec in self:
            if rec.state in ('draft', 'active'):
                # cancel active claim requests
                self.component_line_ids.write({'state': 'cancel'})
                rec.state = 'cancel'
        return True

    def action_reset_to_draft(self):
        for rec in self:
            if rec.state == 'cancel':
                rec.state = 'draft'
        return True

    def action_view_journal_entry(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Journal Entry'),
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': self.journal_move_id.id,
            'context': {},
        }

    # ----------------- HELPERS -----------------

    def _populate_components_from_group(self):
        for rec in self:
            rec.component_line_ids.unlink()
            lines = []
            for comp in rec.group_id.component_ids:
                lines.append((0, 0, {
                    'component_id': comp.id,
                    'partner_id': rec.partner_id.id,
                    'warranty_id': rec.id,
                    'group_id': rec.group_id.id
                }))
            if lines:
                rec.component_line_ids = lines

    def _ensure_active_claim_request(self):
        for rec in self:
            cr = rec.component_line_ids
            if cr:
                cr.write({'state': 'active'})

    # ----------------- STATE SYNC FROM COMPONENTS -----------------

    def _update_state_if_all_components_closed(self):
        """
        If ALL component lines are NOT in ('draft', 'active'), mark warranty as done.
        Otherwise, keep/restore it to in_progress (if it was already started).
        """
        for rec in self:
            if not rec.component_line_ids:
                # No components; don't auto-finish
                continue

            open_lines = rec.component_line_ids.filtered(lambda l: l.state in ('draft', 'active'))
            if not open_lines and rec.state != 'done':
                rec.state = 'done'
            elif open_lines and rec.state == 'done':
                # In case something re-opens a line
                rec.state = 'in_progress'

    # ----------------- ACCOUNTING -----------------

    def _get_warranty_debit_account(self):
        """
        return the debit account (e.g., Warranty Expense).
        """
        self.ensure_one()
        account = self.company_id.warranty_expense_account_id
        if not account:
            raise UserError(_("Please configure a debit (expense) account for warranty postings (e.g., on the Settings)."))
        return account

    def _get_warranty_credit_account(self):
        """
        return the credit account (e.g., Warranty Liability/Provision).
        """
        self.ensure_one()
        account = self.company_id.warranty_liabilities_account_id
        if not account:
            raise UserError(_("Please configure a credit (Liability) account for warranty postings (e.g., on the Settings)."))
        return account

    def _get_warranty_journal(self):
        """
        return the Journal for warranty.
        """
        journal = self.company_id.warranty_journal_id
        if not journal:
            journal = self.env['account.journal'].search([
                ('type', '=', 'general'),
                ('company_id', '=', self.company_id.id)
            ], limit=1)
        if not journal:
            raise UserError(_("No General Journal found for company %s.") % (self.company_id.display_name,))
        return journal

    def _prepare_warranty_move_vals(self):
        """
        Build an account.move vals dict for this warranty.
        - Amount is the sum of component lines: component_id >> warranty_cost
        - accounts and journal get from res.config.settings
        """
        self.ensure_one()

        # Compute amount from component lines
        amount = 0.0
        for line in self.component_line_ids:
            amount += line.component_id.warranty_cost

        if amount <= 0.0:
            # You may choose to allow zero-amount moves; here we block to avoid noise entries.
            raise UserError(_("Warranty amount is zero. Please make sure component lines have prices/quantities."))

        debit_account = self._get_warranty_debit_account()
        credit_account = self._get_warranty_credit_account()
        journal = self._get_warranty_journal()

        date = self.start_date or fields.Date.context_today(self)

        debit_line = {
            'name': _('Warranty: %s') % (self.name or ''),
            'account_id': debit_account.id,
            'partner_id': self.partner_id.id,
            'debit': amount,
            'credit': 0.0,
        }
        credit_line = {
            'name': _('Warranty: %s') % (self.name or ''),
            'account_id': credit_account.id,
            'partner_id': self.partner_id.id,
            'debit': 0.0,
            'credit': amount,
        }

        vals = {
            'move_type': 'entry',
            'date': date,
            'ref': _('Warranty %s - %s') % (self.name or '', self.sale_id.name or ''),
            'journal_id': journal.id,
            'company_id': self.company_id.id,
            'line_ids': [(0, 0, debit_line), (0, 0, credit_line)],
        }
        return vals

    def _create_warranty_move(self):
        """
        Create & post the move; store link on the warranty.
        """
        for rec in self:
            if rec.journal_move_id:
                # Already created
                continue
            vals = rec._prepare_warranty_move_vals()
            move = self.env['account.move'].with_context(default_journal_id=vals.get('journal_id')).create(vals)
            # Post immediately; adjust if your flow wants it left in draft.
            move.action_post()
            rec.journal_move_id = move.id
        return True
