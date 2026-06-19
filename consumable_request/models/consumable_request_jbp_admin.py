# -*- coding: utf-8 -*-
from odoo import models, fields, api, tools
from odoo.exceptions import UserError

class ConsumableRequestJbpAdmin(models.Model):
    _name = 'consumable.request.jbp_admin'
    _description = 'JBP Admin – Requested Items (jbp_draft only)'
    _auto = False
    _table = 'consumable_request_jbp_admin'
    _order = 'project_type, name, id'

    # Join keys / info
    request_id   = fields.Many2one('consumable.request', string='Run No. (Request)', readonly=True)
    name         = fields.Char(string='Run No.', readonly=True)  # request number
    project_type = fields.Char(string='Project Type', readonly=True)

    # Line info
    item_id      = fields.Many2one('consumable.item', string='Item', readonly=True)
    quantity     = fields.Float(string='Qty', readonly=True)

    # Optional context columns (handy in list)
    employee_id  = fields.Many2one('hr.employee', string='Requester', readonly=True)
    description  = fields.Text(string='Keterangan', readonly=True)
    state        = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('jbp_draft', 'JBP Draft'),
        ('jbp_submitted', 'JBP Submitted'),
        ('logistics_done', 'Processed by Logistics'),
    ], string='State', readonly=True)

    # Toggle to submit JBP (virtual)
    jbp_submit_switch = fields.Boolean(
        string='Submit JBP',
        compute='_compute_jbp_submit_switch',
        inverse='_inverse_jbp_submit_switch',
        help='Tick to move the entire Run No. to JBP Submitted. Uncheck does nothing.'
    )
    
    jbp_number = fields.Char(string='JBP Number')

    # --- SQL VIEW
    def init(self):
        tools.drop_view_if_exists(self.env.cr, 'consumable_request_jbp_admin')
        self.env.cr.execute("""
            CREATE VIEW consumable_request_jbp_admin AS
            SELECT
                l.id           AS id,
                r.id           AS request_id,
                r.name         AS name,
                r.project_type AS project_type,
                l.item_id      AS item_id,
                l.quantity     AS quantity,
                r.employee_id  AS employee_id,
                r.description  AS description,
                r.state        AS state,
                r.jbp_number   AS jbp_number           -- <-- expose stored value
            FROM consumable_request_line l
            JOIN consumable_request r ON r.id = l.request_id
            WHERE r.state in ('jbp_draft','jbp_submitted')
        """)

    # Show toggle as on if already submitted (list will auto-disappear after submit anyway)
    def _compute_jbp_submit_switch(self):
        for rec in self:
            rec.jbp_submit_switch = (rec.state == 'jbp_submitted')

    # Ticking the toggle submits the WHOLE Run No. (request)
    def _inverse_jbp_submit_switch(self):
        for rec in self:
            if rec.jbp_submit_switch:
                rec._submit_jbp()

    def _submit_jbp(self):
        for rec in self:
            if not rec.request_id:
                raise UserError("Missing underlying request.")
            if rec.state != 'jbp_draft':
                raise UserError("Only requests in JBP Draft can be submitted.")
            # require manual JBP number before submit
            if not (rec.request_id.jbp_number or rec.jbp_number):
                raise UserError("Please input JBP Number first before submitting.")
            # write state
            rec.request_id.write({'state': 'jbp_submitted'})

    # Inline write support for the toggle in editable tree
    def write(self, vals):
        # allow editing manual JBP number from this view
        if 'jbp_number' in vals:
            for rec in self:
                rec.request_id.write({'jbp_number': vals['jbp_number']})
            vals.pop('jbp_number', None)

        # toggle submit support
        if 'jbp_submit_switch' in vals:
            for rec in self:
                if vals['jbp_submit_switch']:
                    rec._submit_jbp()
            vals.pop('jbp_submit_switch', None)

        # nothing else to write on the SQL view itself
        return True

    @api.model
    def create(self, vals):
        raise UserError("Create is disabled on JBP Admin view.")

    def unlink(self):
        raise UserError("Delete is disabled on JBP Admin view.")