# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.model
    def _get_leasing_partner_group_domain(self):
        lease = self.env.company.leasing_account_id
        if lease:
            return [('partner_group_id.name', '=', lease.name)]
        return []

    supervisor_id = fields.Many2one(
        'res.users',
        string="Supervisor",
        compute="_compute_sales_supervisor"
    )
    branch_manager_id = fields.Many2one(
        'res.users',
        string="Kepala Cabang",
        compute="_compute_sales_kepala_cabang"
    )
    admin_id = fields.Many2one(
        'res.users',
        string="Administrasi"
    )
    order_type = fields.Selection(
        string='Order Type',
        selection=[
            ('spk', 'SPK'),
            ('sales_order', 'Sales Order'),
        ],
        default='sales_order',
        compute='_compute_order_type',
        store=True
    )
    company_type = fields.Selection(
        string='Company Type',
        selection=[
            ('odoo_default', 'Odoo Default'),
            ('dealer', 'Dealer, Sparepart & After Sales Services'),
            ('atpm', 'ATPM'),
            ('assembly', 'Assembly')
        ],
        related="company_id.company_type"
    )
    sales_discount = fields.Monetary(
        string="Discount",
        compute="_compute_sales_discount",
        store=True,
    )
    spk_number = fields.Char(
        string="No. SPK",
        readonly=True,
        copy=False
    )
    spk_date = fields.Date(
        string="SPK Date",
        default=fields.Datetime.now
    )
    delivery_date = fields.Date(
        string="Delivery Date"
    )
    customer_type = fields.Selection(
        [
            ('personal', 'Personal'),
            ('company', 'Company')
        ],
        compute='_get_customer_type'
    )
    terms_condition_id = fields.Many2one(
        'terms.condition',
        string="Terms & Condition",
        domain=[('type', '=', 'spk')]
    )
    sales_type = fields.Selection(
        [
            ('credit', 'Credit'),
            ('cash', 'Cash')
        ]
    )
    leasing_account_id = fields.Many2one(
        'res.partner',
        string="Leasing Account",
        domain=_get_leasing_partner_group_domain
    )
    registration_id = fields.Many2one(
        'res.partner',
        string="STNK/BPKB Name",
        domain=[('partner_group_id.type', 'in', ('sales', 'sales_purchase'))]
    )
    model_id = fields.Many2one(
        'product.template',
        string="Model",
        compute='_compute_vehicle_information',
        store=True
    )
    color_id = fields.Many2one(
        'product.attribute.value',
        string="Warna",
        compute='_compute_vehicle_information',
        store=True
    )
    attr_color_id = fields.Many2one(
        'product.attribute',
        string="Attribute Color",
        compute='_compute_vehicle_information',
        store=True
    )
    serial_number_ids = fields.Many2many(
        'stock.lot',
        string="Serial Numbers",
        compute="_compute_serial_number_id"
    )
    skel_number = fields.Char(
        string="No. Rangka",
    )
    engine_number = fields.Char(
        string="No. Mesin",
    )
    production_year = fields.Char(
        string="Tahun Produksi",
    )
    content = fields.Html(
        string='Content',
        related='terms_condition_id.content',
        store=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                seq_date = fields.Datetime.context_timestamp(
                    self, fields.Datetime.to_datetime(vals['date_order'])
                ) if 'date_order' in vals else None
                vals['name'] = self.env['ir.sequence'].with_company(vals.get('company_id')).next_by_code(
                    'sale.order', sequence_date=seq_date) or _("New")

        return super().create(vals_list)

    @api.constrains('order_line')
    def _check_single_spk_category(self):
        for order in self:
            spk_count = sum(1 for line in order.order_line if line.product_id.commercial_category == 'spk')
            if spk_count > 1:
                raise ValidationError(_("An order cannot have more than one line with the 'spk' commercial category."))

    @api.depends('order_line', 'order_line.discount')
    def _compute_sales_discount(self):
        for order in self:
            total_discount = 0.0
            for line in order.order_line:
                if line.product_template_id.commercial_category == 'discount_dealer':
                    total_discount += abs(line.price_subtotal)
                elif line.discount:
                    total_discount += (line.price_unit *
                                       line.product_uom_qty * line.discount) / 100
            order.sales_discount = total_discount

    @api.depends('user_id')
    def _compute_sales_supervisor(self):
        for record in self:
            record.supervisor_id = record.user_id.employee_id.parent_id.user_id.id if record.user_id else False

    @api.depends('user_id')
    def _compute_sales_kepala_cabang(self):
        for record in self:
            record.branch_manager_id = record.company_id.branch_manager_id if record.user_id else False

    @api.depends('order_line', 'order_line.product_id.commercial_category')
    def _compute_order_type(self):
        for record in self:
            if 'spk' in record.order_line.mapped('product_id.commercial_category'):
                record.order_type = 'spk'
            else:
                record.order_type = 'sales_order'

    @api.depends('order_line', 'order_line.product_id')
    def _compute_vehicle_information(self):
        for record in self:
            record.model_id = False
            record.color_id = False
            record.attr_color_id = False
            if record.order_line:
                for line in record.order_line:
                    if line.product_id.commercial_category == 'spk':
                        record.model_id = line.product_id.product_tmpl_id.id
                        variants = line.product_id.product_template_variant_value_ids.filtered(
                            lambda v: v.attribute_id.is_spk_color)
                        record.color_id = variants[0].product_attribute_value_id.id if variants else False
                        record.attr_color_id = variants[0].attribute_id.id if variants else False
                        break

    @api.depends('partner_id.is_company')
    def _get_customer_type(self):
        for record in self:
            record.customer_type = 'company' if record.partner_id.is_company else 'personal'

    @api.depends(
        'picking_ids.state',
        'picking_ids.picking_type_id.code',
        'picking_ids.move_line_ids.product_id',
        'picking_ids.move_line_ids.lot_id',
    )
    def _compute_serial_number_id(self):
        """
        Compute the latest (by create_date) serial/lot used in any *outgoing* done picking.

        Optimization notes:
        - Avoids in-memory `.filtered()`/`.sorted()` on potentially large recordsets.
        - Uses a single `search` with ORDER + LIMIT 1.
        - Assigns the Many2one with a record, not an ID.
        """
        SML = self.env['stock.move.line']
        for rec in self:
            if not rec.picking_ids:
                rec.serial_number_ids = False
                continue

            ml = SML.search([
                ('picking_id', 'in', rec.picking_ids.ids),
                ('picking_id.state', '=', 'done'),
                ('picking_id.picking_type_id.code', '=', 'outgoing'),
                ('lot_id', '!=', False),
            ], order='create_date desc, id desc')

            rec.serial_number_ids = ml.mapped('lot_id') or False