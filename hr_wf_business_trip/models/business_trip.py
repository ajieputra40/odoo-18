# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date, timedelta

class HRWorkflowBusinessTrip(models.Model):
    _name = "hr.workflow.business.trip"
    _description = "Business Trip Workflow"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "create_date desc"

    name = fields.Char(
        string="Reference",
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('hr.workflow.business.trip')
    )
    l1_user_id = fields.Many2one("res.users", compute="_compute_chain", store=True)

    employee_id = fields.Many2one('hr.employee', string="Employee", required=True,
                                  default=lambda self: self.env.user.employee_id)
    employee_nik = fields.Char(
        related="employee_id.x_nik_karyawan",
        string="NIK Karyawan",
        store=False,
        readonly=True,
    )
    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    destination = fields.Char(string="Destination", required=True)
    purpose = fields.Text(string="Purpose")
    ticket_required = fields.Boolean(string="Needs Ticket?")
    hotel_required = fields.Boolean(string="Needs Hotel?")
    project_code = fields.Char(string="Project Code")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('l1', 'L1 Verification'),
        ('hod', 'HOD Budget Check'),
        ('ga', 'GA Arrangement'),
        ('finance', 'Finance Approval'),
        ('done', 'Completed'),
        ('cancel', 'Cancelled'),
    ], string="Status", default='draft', tracking=True)

    # --- Settlement flags ---
    settlement_notified = fields.Boolean(string="Settlement Reminder Sent", readonly=True)
    settlement_confirm_l1 = fields.Boolean(string="L1 Settlement Confirmed")
    settlement_confirm_ga = fields.Boolean(string="GA Settlement Confirmed")
    settlement_confirm_finance = fields.Boolean(string="Finance Settlement Confirmed")

    @api.depends("employee_id", "employee_id.parent_id", "employee_id.parent_id.parent_id")
    def _compute_chain(self):
        for rec in self:
            l1_emp = rec.employee_id.parent_id
            rec.l1_user_id = l1_emp.user_id.id if l1_emp and l1_emp.user_id else False

    # --- Actions ---
    def action_submit_l1(self):
        for rec in self:
            if not rec.employee_id.parent_id:
                raise UserError("No L1 found for this employee.")
            rec.state = 'l1'

    def action_l1_approve(self):
        for rec in self:
            if rec.l1_user_id != self.env.user:
                raise UserError(_("Only the assigned L1 approver can approve this step."))
            self.write({'state': 'hod'})

    def action_hod_approve(self):
        self.write({'state': 'ga'})

    def action_ga_approve(self):
        self.write({'state': 'finance'})

    def action_finance_approve(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    # --- Settlement confirmations ---
    def action_confirm_settlement_l1(self):
        self.write({'settlement_confirm_l1': True})

    def action_confirm_settlement_ga(self):
        self.write({'settlement_confirm_ga': True})

    def action_confirm_settlement_finance(self):
        self.write({'settlement_confirm_finance': True})

    # --- Cron job ---
    @api.model
    def _cron_send_settlement_reminders(self):
        today = date.today()
        trips = self.search([
            ('state', '=', 'done'),
            ('end_date', '!=', False),
            ('settlement_notified', '=', False),
        ])
        for trip in trips:
            reminder_date = trip.end_date + timedelta(days=3)
            if today >= reminder_date:
                # Send reminder activity to L1, GA, and Finance
                trip.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary="Settlement Reminder",
                    note="Please complete settlement confirmation for business trip %s." % trip.name,
                    user_id=self.env.user.id,
                    date_deadline = fields.Date.to_string(date.today()),
                )
                trip.settlement_notified = True
