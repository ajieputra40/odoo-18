from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import date
import logging

_logger = logging.getLogger(__name__)

class DutyRoster(models.Model):
    _name = 'duty.roster'
    _description = 'Duty Roster'
    _inherit = ['mail.thread']

    # def _get_project_code_selection(self):
    #     project_codes = self.env['hr.employee'].search([]).mapped('x_project_code')
    #     project_codes = list(filter(None, project_codes))
    #     unique_codes = list(set(project_codes))
    #     return [(code, code) for code in unique_codes]

    # project_code = fields.Selection(
    #     selection=_get_project_code_selection,
    #     string='Project Code'
    # )

    name = fields.Char(string='Duty Roster Number', required=True,
                       default=lambda self: self.env['ir.sequence'].next_by_code('duty.roster'))
    
    user_id = fields.Many2one('res.users', string='Submitted By', default=lambda self: self.env.user, readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Service Manager',
                                   default=lambda self: self.env.user.employee_id, readonly=True)
    sm_nik = fields.Char(string='SM NIK', compute='_compute_sm_nik', store=True, readonly=True)
    sm_designation = fields.Char(string='SM Designation', compute='_compute_sm_nik', store=True, readonly=True)

    submit_month = fields.Selection(
        [(str(i), date(1900, i, 1).strftime('%B')) for i in range(1, 13)],
        string='Submit Month',
        required=True,
        tracking=True
    )

    date = fields.Date(string='Submitted Date', default=fields.Date.today, readonly=True)
    project_id = fields.Many2one('project.project', string='Project')
    # project_code = fields.Char(string='Project Code', readonly=True, default=lambda self: self._get_project_code())
    task_description = fields.Text(string='Remarks')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted_psm', 'Submitted to PSM'),
        ('approved_psm', 'Approved by PSM'),
        ('rejected', 'Rejected')
    ], string='Status', default='draft', tracking=True)

    manager_id = fields.Many2one('hr.employee', string='Manager', compute='_compute_manager_id', store=True)
    psm_id = fields.Many2one('res.users', string='PSM')  # Optional auto-assign
    line_ids = fields.One2many('duty.roster.line', 'roster_id', string='Employee Details')

    def action_duplicate_roster(self):
        for record in self:
            # Generate new sequence
            new_name = self.env['ir.sequence'].next_by_code('duty.roster')
            
            # Duplicate main record without lines
            new_roster = record.copy(default={
                'name': f"COPY - {record.name}",
                'state': 'draft',
            })

            # Duplicate lines
            for line in record.line_ids:
                line.copy(default={'roster_id': new_roster.id})

            return {
                'type': 'ir.actions.act_window',
                'res_model': 'duty.roster',
                'view_mode': 'form',
                'res_id': new_roster.id,
                'target': 'current',
            }

    # @api.model
    # def _get_project_code(self):
    #     employee = self.env.user.employee_id
    #     return employee.x_project_code if employee else False

    @api.depends('employee_id')
    def _compute_manager_id(self):
        for record in self:
            record.manager_id = record.employee_id.parent_id

    @api.depends('employee_id')
    def _compute_sm_nik(self):
        for record in self:
            record.sm_nik = record.employee_id.x_nik_karyawan
            record.sm_designation = record.employee_id.x_designation

    def action_submit_psm(self):
        warning_model = self.env['duty.roster.warning']
        warning_model.search([('roster_id', '=', self.id)]).unlink()

        warning_employees = []

        changes = []

        # for line in self.line_ids:
        #     _logger.info(f"🔄 Subuh ah {line}")

        #     emp = line.employee_id
        #     update_vals = {}
        #     for field in ['x_position', 'x_sub_position', 'x_employee_status_actual']:
        #         line_val = getattr(line, field, False)
        #         emp_val = getattr(emp, field, False)
        #         if line_val != emp_val:
        #             update_vals[field] = line_val

        #     if update_vals:
        #         _logger.info(f"🔄 Updating Employee {emp.name} with: {update_vals}")
        #         emp.write(update_vals)

        #     contract_end = emp.x_contract_end_date
        #     emp_name = emp.name or 'Unknown'
        #     _logger.info(f"🔎 Checking contract for {emp_name} — End Date: {contract_end}")
        #     if contract_end and (contract_end - date.today()).days < 14:
        #         _logger.info(f"🔄 buat ah {emp.id}")

        #         warning_model.create({
        #             'employee_id': emp.id,
        #             'roster_id': self.id,
        #             'status': 'warning_employee',
        #         })
        #         warning_employees.append(emp.name)

        #         # Append change note
        #         changes.append("Contract ends in less than 14 days")

        #         # Update change tracking fields
        #         emp.x_changed_after_sync = True
        #         existing_notes = emp.x_changed_fields or ""
        #         combined_notes = existing_notes + ("\n" if existing_notes else "") + "\n".join(changes)
        #         emp.x_changed_fields = combined_notes

        #     if emp.x_changed_after_sync:
        #         _logger.info(f"⚠️ Employee {emp.name} has unsynced changes — creating warning.")
        #         warning_model.create({
        #             'employee_id': emp.id,
        #             'roster_id': self.id,
        #             'status': 'warning_employee',
        #         })
        #         warning_employees.append(emp.name)


        warned_employee_ids = set()
        warning_employees = []

        for line in self.line_ids:
            _logger.info(f"🔄 Subuh ah {line}")

            emp = line.employee_id
            update_vals = {}
            for field in ['x_position', 'x_sub_position', 'x_employee_status_actual']:
                line_val = getattr(line, field, False)
                emp_val = getattr(emp, field, False)
                if line_val != emp_val:
                    update_vals[field] = line_val

            if update_vals:
                _logger.info(f"🔄 Updating Employee {emp.name} with: {update_vals}")
                emp.write(update_vals)

            contract_end = emp.x_contract_end_date
            emp_name = emp.name or 'Unknown'
            _logger.info(f"🔎 Checking contract for {emp_name} — End Date: {contract_end}")

            # Check 1 — Contract ending soon
            if emp.id not in warned_employee_ids and contract_end and (contract_end - date.today()).days < 14:
                _logger.info(f"🔄 buat ah {emp.id}")

                warning_model.create({
                    'employee_id': emp.id,
                    'roster_id': self.id,
                    'status': 'warning_employee',
                })
                warned_employee_ids.add(emp.id)
                warning_employees.append(emp.name)

                # Append change note
                changes.append("Contract ends in less than 14 days")

                # Update change tracking fields
                emp.x_changed_after_sync = True
                existing_notes = emp.x_changed_fields or ""
                combined_notes = existing_notes + ("\n" if existing_notes else "") + "\n".join(changes)
                emp.x_changed_fields = combined_notes

            # Check 2 — Unsynced changes
            if emp.id not in warned_employee_ids and emp.x_changed_after_sync:
                _logger.info(f"⚠️ Employee {emp.name} has unsynced changes — creating warning.")
                warning_model.create({
                    'employee_id': emp.id,
                    'roster_id': self.id,
                    'status': 'warning_employee',
                })
                warned_employee_ids.add(emp.id)
                warning_employees.append(emp.name)

        self.write({'state': 'submitted_psm'})

        self._send_submit_notification(warning_employees)



    def action_approve_psm(self):
        self.write({'state': 'approved_psm'})

    def action_reject(self):
        self.write({'state': 'rejected'})

    def _send_submit_notification(self, warning_employees):
        employee_list = (
            "No employees were flagged in this submission."
            if not warning_employees else
            "\n".join(f"- {name}" for name in warning_employees)
        )

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        warnings_url = f"{base_url}/web#model=duty.roster.warning&view_type=list"

        mail_subject = f"Duty Roster {self.name} Dikirim - Termasuk Warning Employees"
        employee_list_html = employee_list.replace('\n', '<br/>')

        mail_body = f"""
        Halo,<br/><br/>
        Duty Roster <strong>{self.name}</strong> telah dikirim.<br/><br/>
        <strong>Karyawan yang terdeteksi memiliki peringatan:</strong><br/>
        {employee_list_html}<br/><br/>
        Anda dapat melihat detail peringatan <a href="{warnings_url}">di sini</a>.<br/><br/>
        Salam,<br/>
        Sistem Duty Roster Odoo
        """

        # groups = self.env.ref('duty_roster.duty_roster_sm_role') | self.env.ref('duty_roster.duty_roster_hr_role')
        # recipients = groups.users.filtered(lambda u: u.email).mapped('partner_id.email')

        # group_users = self.env.ref('duty_roster.duty_roster_psm_role').users | \
        #       self.env.ref('duty_roster.duty_roster_hr_role').users

        # employees = self.env['hr.employee'].search([
        #     ('user_id', 'in', group_users),
        #     ('work_email', '!=', False),
        #     ('work_email', '!=', '')
        # ])

        # recipients = employees.mapped('work_email')

        recipients = [
            'ajie.putra.perdana@pmt.co.id',
            'muhammad.iqbal@pmt.co.id',
            'sanya.andari@pmt.co.id'
        ]



        # _logger.warning("Employeesssssss found: %s", employees)
        # _logger.warning("Group Users: %s", group_users.ids)
        # _logger.warning("Recipients: %s", recipients)


        if not recipients:
            _logger.warning("📭 No recipients found in duty_roster_sm_role or duty_roster_hr_role groups")
            return

        mail_values = {
            'subject': mail_subject,
            'body_html': mail_body,
            'email_to': ','.join(recipients),
            'email_from': 'no-reply@pmt.co.id', 
            'auto_delete': True,
        }
        self.env['mail.mail'].sudo().create(mail_values).send()