# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class WarrantyClaimRequest(models.Model):
    _name = 'warranty.claim.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Warranty Claim Request'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(
        string   = _('Claim Request'),
        readonly = True,
        copy     = False,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string   = _('Customer'),
        required = True,
    )
    warranty_id = fields.Many2one(
        'customer.warranty',
        string   = _('Warranty No'),
        required = True,
        domain   = "[('partner_id', '=', partner_id), ('state', '=', 'active')]",
    )
    component_id = fields.Many2one(
        'warranty.component',
        string   = _('Warranty Name'),
    )
    odometer_km = fields.Integer(
        string   = _('Odometers (KM)'),
        related  = 'component_id.odometer_km',
        readonly = True,
        store    = True,
    )
    duration_months = fields.Integer(
        string   = _('Warranty Duration (Months)'),
        compute  = '_compute_duration_months',
        store    = True,
        readonly = True,
    )
    start_date = fields.Date(
        string   = _('Start Date'),
        related  = 'warranty_id.start_date',
        store    = True,
        readonly = True,
    )
    warranty_invoice_id = fields.Many2one(
        'account.move',
        string   = _('Warranty Invoice'),
        readonly = True,
        help     = _('Displays the invoice from the repair for the warranty claim.')
    )
    group_id = fields.Many2one(
        'warranty.group',
        string   = _('Warranty Group'),
        compute  = '_compute_from_warranty',
        store    = True,
    )
    warranty_component_category = fields.Selection(
        related='component_id.category',
        store=True
    )
    product_tmpl_id = fields.Many2one(
        'product.template',
        string   = _('Product'),
        compute  = '_compute_from_warranty',
        store    = True,
    )
    product_id = fields.Many2one(
        'product.product',
        string   = _('Variant'),
        compute  = '_compute_from_warranty',
        store    = True,
    )
    lot_id = fields.Many2one(
        'stock.lot',
        string   = _('Serial Number'),
        compute  = '_compute_from_warranty',
        store    = True,
    )
    line_ids = fields.One2many(
        'warranty.claim.request.line',
        'claim_request_id',
        string = _('Claim Request Lines'),
    )
    company_id = fields.Many2one(
        'res.company',
        string   = _('Company'),
        default  = lambda self: self.env.company.id,
        index    = True,
        readonly = True,
    )
    state = fields.Selection(
        selection = [
            ('draft',    _('Draft')),
            ('active',   _('Active')),
            ('in_progress',   _('In Progress')),
            ('claim',    _('Claim')),
            ('cancel',   _('Cancelled')),
            ('expired',  _('Expired')),
        ],
        default = 'draft',
        string  = _('Status'),
        tracking = True,
    )
    repair_id = fields.Many2one(
        'repair.order',
        string   = _('Repair Order'),
        readonly = True,
    )
    end_date = fields.Date(
        string   = _('End Date'),
        compute  = '_compute_end_date',
        store    = True,
        readonly = True,
    )

    @api.depends('component_id.duration_months')
    def _compute_duration_months(self):
        for rec in self:
            rec.duration_months = rec.component_id.duration_months or 0

    @api.depends('duration_months', 'start_date')
    def _compute_end_date(self):
        for rec in self:
            if rec.duration_months and rec.start_date:
                rec.end_date = rec.start_date + relativedelta(months=rec.duration_months)
            else:
                rec.end_date = False

    @api.model
    def _cron_search_and_expire_records(self):
        expired_records = self.search([
            ('state', 'in', ('active', 'claim')),
            ('end_date', '<', fields.Date.today())
        ])
        expired_records.action_expired()

    @api.depends('warranty_id')
    def _compute_from_warranty(self):
        for rec in self:
            w = rec.warranty_id
            rec.group_id = w.group_id.id if w else False
            rec.product_tmpl_id = w.product_tmpl_id.id if w else False
            rec.product_id = w.product_id.id if w else False
            rec.lot_id = w.lot_id.id if w else False

    @api.depends('warranty_id')
    def _compute_components(self):
        for rec in self:
            rec.component_ids = [(6, 0, rec.warranty_id.group_id.component_ids.ids)] if rec.warranty_id and rec.warranty_id.group_id else [(5, 0, 0)]

    def action_active_warranty(self):
        for rec in self:
            if not rec.name:
                rec.name = self.env['ir.sequence'].next_by_code('warranty.claim.request')

            if not self.env.context.get('repair'):
                rec._populate_product_from_component()

            rec.state = 'active'
            rec._touch_parent_warranty()
        return True

    def _populate_product_from_component(self):
        for rec in self:
            rec.sudo().line_ids.unlink()
            lines = []
            for prod in rec.component_id.line_ids:
                lines.append((0, 0, {
                    'claim_request_id': rec.id,
                    'product_id': prod.product_id.id,
                    'quantity': prod.quantity,
                    'price': prod.price,
                    'currency_id': prod.currency_id.id
                }))
            if lines:
                rec.line_ids = lines

    def action_cancel(self):
        self.write({'state': 'cancel'})
        self._touch_parent_warranty()
        return True

    def action_expired(self):
        self.write({'state': 'expired'})
        self._touch_parent_warranty()
        return True

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
        return True

    def action_in_progress_change_state(self):
        for rec in self:
            rec.write({'state': 'in_progress'})
            rec._touch_parent_warranty()

    def action_claim_change_state(self):
        for rec in self:
            rec.write({'state': 'claim'})
            rec._touch_parent_warranty()


    def action_view_repair_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Repairs'),
            'res_model': 'repair.order',
            'view_mode': 'form',
            'res_id': self.repair_id.id,
            'context': {},
        }

    def action_claim(self):
        if not self:
            return True

        if any(claim.state != 'active' for claim in self):
            raise UserError(_('Only claims with state "active" can be processed.'))

        # Check if all claims belong to the same partner
        if len(self.mapped('partner_id')) > 1:
            raise UserError(_('All selected warranty claims must belong to the same customer.'))

        return {
            'type': 'ir.actions.act_window',
            'name': _('Odometer Actual (KM)'),
            'res_model': 'warranty.claim.odometer.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('ics_warranty_management.warranty_claim_odometer_wizard_form_view').id,
            'target': 'new',
            'context': {
                'default_claim_ids': self.ids,
            },
        }

    def _touch_parent_warranty(self):
        for line in self:
            if line.warranty_id:
                line.warranty_id._update_state_if_all_components_closed()

    # ---------- Helpers ----------
    def _prepare_repair_vals(self, odometer_actual_km=None):
        """Payload for repair.order.create()."""
        self.ensure_one()
        vals = {
            'partner_id': self.partner_id.id,
            'product_id': self.product_id.id or (self.product_tmpl_id.product_variant_id.id if self.product_tmpl_id else False),
            'lot_id': self.lot_id.id,
            'under_warranty': False,
            'warranty_claim_request_ids': [(6, 0, [self.id])],
            'company_id': self.company_id.id,
        }
        ops_cmds = self._prepare_operation_commands()
        if ops_cmds:
            vals['move_ids'] = ops_cmds
        if odometer_actual_km is not None:
            vals['odometer_actual_km'] = odometer_actual_km
        return vals

    def _prepare_operation_commands(self):
        """Return a list of (0, 0, vals) for repair operations, built from line_ids."""
        self.ensure_one()
        cmds = []
        for line in self.line_ids:
            op_vals = self._prepare_repair_operation_vals(line)
            if op_vals:
                cmds.append((0, 0, op_vals))
        return cmds

    def _prepare_repair_operation_vals(self, line):
        """
        Map one claim line to one repair.operation (repair.line) dict.
        Keep this small & deterministic; other modules can extend via super().
        """
        self.ensure_one()
        product = line.product_id
        if not product:
            return False

        vals = {
            'name': product.display_name or product.name,
            'product_id': product.id,
            'is_warranty': True,
            'qty_warranty': line.quantity,
            'product_uom': product.uom_id.id,
            'product_uom_qty': line.quantity or 1.0,
            'repair_line_type': 'add',
            'price_unit': line.price or 0.0,
        }
        # Optional enrichments when you have them:
        if hasattr(line, 'lot_id') and line.lot_id:
            vals['lot_id'] = line.lot_id.id
        return vals