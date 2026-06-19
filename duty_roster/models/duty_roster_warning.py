from odoo import models, fields

class DutyRosterWarning(models.Model):
    _name = 'duty.roster.warning'
    _description = 'Duty Roster Contract End Warning'

    employee_id = fields.Many2one('hr.employee', string='Employee', domain="[]", required=True)
    contract_end_date = fields.Date(string='Contract End Date', related='employee_id.x_contract_end_date', readonly=True)
    roster_id = fields.Many2one('duty.roster', string='Related Duty Roster')
    project_code = fields.Char(related='employee_id.x_project_code', string='Project Code')
    status = fields.Selection([
        ('pending_hr', 'Pending HR Confirmation'),
        ('confirmed', 'Confirmed'),
        ('excluded', 'Excluded'),
        ('warning_employee', 'Warning Employee'),
        ('submitted_psm', 'Submitted')
    ], string='Status', default='pending_hr')
    note_from_hr = fields.Text(related='employee_id.x_changed_fields', string='Remarks')

    def action_confirm_warning(self):
        for rec in self:
            rec.status = 'submitted_psm'
        return {
            'type': 'ir.actions.act_window',
            'name': 'HR Confirmations',
            'res_model': 'duty.roster.warning',
            'view_mode': 'list,form',
            'domain': [('status', '=', 'warning_employee')],
            'target': 'current',
            'context': self.env.context,
        }

    def action_exclude_warning(self):
        for rec in self:
            rec.status = 'excluded'

    # def action_blacklist_employee(self):
    #     for rec in self:
    #         if rec.employee_id:
    #             rec.employee_id.duty_roster_blacklist = True
    #             rec.status = 'excluded'

    #         # return self.env.ref('duty_roster.action_duty_roster_warning').read()[0]

    def action_blacklist_employee(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Blacklist Reason',
            'res_model': 'blacklist.reason.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_warning_id': self.id,
            },
        }