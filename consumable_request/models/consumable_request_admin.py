# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError

class ConsumableRequestAdmin(models.Model):
    _name = 'consumable.request.admin'
    _description = 'Consumable Request Admin'
    _auto = False
    _order = 'id desc'

    request_id = fields.Many2one('consumable.request', string='Request', readonly=True)

    name = fields.Char(string='Run No.', readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Requester', readonly=True)

    project_type = fields.Char(string='Project', readonly=True)
    project_area = fields.Char(string='Project Area', readonly=True)
    items_summary = fields.Text(string='Items & Qty', readonly=True)
    description = fields.Text(string='Keterangan', readonly=True)

    approval = fields.Selection(
        [('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Approval'
    )
    pr_number_bc = fields.Char(string='PR Number (BC)')
    po_number_bc = fields.Char(string='PO Number (BC)')
    status_progress = fields.Selection([
        ('cancel', 'Cancel'),
        ('closed', 'Closed'),
        ('po_created', 'PO Created'),
        ('waiting_payment', 'Waiting Payment'),
        ('waiting_po_creation', 'Waiting PO Creation'),
    ], string='Status')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('jbp_draft', 'JBP Draft'),
        ('jbp_submitted', 'JBP Submitted'),
        ('logistics_done', 'Processed by Logistics')
    ], string='State', readonly=True)

    jbp_draft_switch = fields.Boolean(
        string='Set JBP Draft',
        compute='_compute_jbp_draft_switch',
        inverse='_inverse_jbp_draft_switch',
        help='Tick to move the underlying request into JBP Draft. Unchecking does nothing.'
    )

    def _compute_jbp_draft_switch(self):
        for rec in self:
            rec.jbp_draft_switch = (rec.state == 'jbp_draft')

    def _inverse_jbp_draft_switch(self):
        for rec in self:
            if rec.jbp_draft_switch:
                rec._set_state_jbp_draft()

    def _set_state_jbp_draft(self):
        for rec in self:
            if not rec.request_id:
                raise UserError("Missing underlying request record.")
            if rec.state == 'draft':
                raise UserError("Submit the request first before moving to JBP Draft.")
            if rec.state in ('logistics_done',):
                raise UserError("Cannot move to JBP Draft after Logistics processed.")
            if rec.state == 'jbp_draft':
                continue
            rec.request_id.write({'state': 'jbp_draft'})

    def init(self):
        self.env.cr.execute("""DROP VIEW IF EXISTS consumable_request_admin CASCADE""")
        self.env.cr.execute("""
            CREATE VIEW consumable_request_admin AS
            SELECT
                r.id AS id,
                r.id AS request_id,
                r.name,
                r.employee_id,
                -- sesuaikan kolom di bawah dengan field milikmu di hr_employee
                r.project_type  AS project_type,
                r.project_area  AS project_area,

                r.description,
                r.approval,
                r.pr_number_bc,
                r.po_number_bc,
                r.status_progress,
                r.state,

                (
                    SELECT string_agg(
                        COALESCE(i.name, '-') || ' x ' ||
                        TRIM(TO_CHAR(l.quantity, 'FM999999999.##')),
                        ', ' ORDER BY i.name
                    )
                    FROM consumable_request_line l
                    LEFT JOIN consumable_item i ON i.id = l.item_id
                    WHERE l.request_id = r.id
                ) AS items_summary

            FROM consumable_request r
            LEFT JOIN hr_employee e ON e.id = r.employee_id
        """)

    def write(self, vals):
        if 'jbp_draft_switch' in vals:
            for rec in self:
                if vals['jbp_draft_switch']:
                    rec._set_state_jbp_draft()
            # remove it so we don't try to "write" it to the SQL view
            vals.pop('jbp_draft_switch', None)
            
        allowed = {'approval', 'pr_number_bc', 'po_number_bc', 'status_progress'}
        to_write = {k: v for k, v in vals.items() if k in allowed}
        if not to_write:
            return True

        if to_write.get('po_number_bc') and 'status_progress' not in to_write:
            to_write['status_progress'] = 'po_created'

        records = self.env['consumable.request'].browse(self.ids)
        if any(rec.state == 'draft' for rec in records):
            raise UserError("Approval/PR/PO/Status hanya boleh diisi setelah request di-submit.")

        records.write(to_write)
        return True

    @api.model
    def create(self, vals):
        raise UserError("Pembuatan request baru dilakukan dari halaman Requests (user), bukan dari Admin view.")

    def unlink(self):
        raise UserError("Tidak dapat menghapus dari Admin view.")