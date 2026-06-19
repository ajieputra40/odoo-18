from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class ConsumableRequest(models.Model):
    _name = 'consumable.request'
    _description = 'Consumable Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # General Info
    name = fields.Char(string="Request Number", required=True, copy=False, readonly=True, default="New")
    employee_id = fields.Many2one('hr.employee', string="NIK/Nama", required=True)
    email = fields.Char(string="Email", readonly=True, store=True)
    company_id = fields.Many2one('res.company', string="Company", readonly=True, store=True)
    department_id = fields.Many2one('hr.department', string="Department", readonly=True, store=True)
    project_type = fields.Char(string="Project Type", store=True, readonly=True)
    project_area = fields.Many2one('project.area', string="Project Area", required=True)
    items_summary = fields.Text(string="Items & Qty", compute='_compute_items_summary', store=False)

    @api.depends('item_ids.item_id', 'item_ids.quantity')
    def _compute_items_summary(self):
        for rec in self:
            parts = []
            for line in rec.item_ids:
                if not line.item_id:
                    continue
                qty = int(line.quantity) if isinstance(line.quantity, float) and line.quantity.is_integer() else line.quantity
                parts.append(f"{line.item_id.display_name} x {qty}")
            rec.items_summary = ", ".join(parts)

    # Requested Items (One2many)
    item_ids = fields.One2many('consumable.request.line', 'request_id', string="Requested Items")

    # Reason & Urgency
    reason_type = fields.Selection([
        ('new', 'Pembelian Baru / New Purchase'), 
        ('stolen', 'Dicuri / Stolen'),
        ('lost', 'Hilang / Lost'),
        ('additional', 'Penambahan / Additional'),
        ('broken', 'Rusak / Broken')
    ], string="Alasan Permintaan", required=True)

    description = fields.Text(string="Keterangan Kebutuhan")
    attachment = fields.Binary(string="Upload Foto/Dokumen")
    attachment_filename = fields.Char(string="File Name")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('jbp_draft', 'JBP Draft'),
        ('jbp_submitted', 'JBP Submitted'),
        ('logistics_done', 'Processed by Logistics')
    ], default='draft', string='State', readonly=True)

    approval = fields.Selection(
        [
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        string="Approval",
        tracking=True,
        help="Leave empty until a decision is made."
    )

    pr_number_bc = fields.Char(
        string="PR Number (BC)",
        tracking=True,
        help="Purchase Requisition number from Business Central."
    )

    po_number_bc = fields.Char(
        string="PO Number (BC)",
        tracking=True,
        help="Purchase Order number from Business Central."
    )

    status_progress = fields.Selection(
        [
            ('cancel', 'Cancel'),
            ('closed', 'Closed'),
            ('po_created', 'PO Created'),
            ('waiting_payment', 'Waiting Payment'),
            ('waiting_po_creation', 'Waiting PO Creation'),
        ],
        string="Status",
        tracking=True,
        help="Operational status for this request in SCM/BC flow."
    )

    jbp_number = fields.Char(
        string='JBP Number',
        copy=False,
        tracking=True,
        index=True,
    )


    @api.model
    def create(self, vals):
        employee = self.env['hr.employee'].browse(vals.get('employee_id'))
        if employee:
            vals.setdefault('email', employee.x_personal_email)
            vals.setdefault('company_id', employee.company_id.id)
            vals.setdefault('department_id', employee.department_id.id)
            vals.setdefault('project_type', employee.x_project_code)

        if vals.get('name', 'New') in (False, '/', 'New'):
            vals['name'] = self.env['ir.sequence']\
                .with_context(company_id=vals.get('company_id'))\
                .next_by_code('consumable.request') or 'New'

        return super().create(vals)

    def action_submit(self):
        template = self.env['mail.template'].search([
            ('name', '=', 'Consumable Request Notification')
        ], limit=1)
        _logger.error(f"Unexpectesssssd error: {template}")

        for record in self:
            if not template:
                raise UserError("Email template not found")
            template.send_mail(record.id, force_send=True)
            record.state = 'submitted'

    def action_project_controlled(self):
        for record in self:
            record.state = 'project_controlled'

    def action_scm_reviewed(self):
        for record in self:
            record.state = 'scm_reviewed'

    def action_logistics_done(self):
        for record in self:
            record.state = 'logistics_done'

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        if self.employee_id:
            self.email = self.employee_id.x_personal_email
            self.company_id = self.employee_id.company_id
            self.department_id = self.employee_id.department_id
            self.project_type = self.employee_id.x_project_code