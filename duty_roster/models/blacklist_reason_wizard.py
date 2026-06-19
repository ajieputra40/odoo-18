from odoo import models, fields, api

class BlacklistReasonWizard(models.TransientModel):
    _name = 'blacklist.reason.wizard'
    _description = 'Blacklist Reason Wizard'

    reason = fields.Text('Blacklist Reason', required=True)
    warning_id = fields.Many2one('duty.roster.warning', string='Warning Record')

    def confirm_blacklist(self):
        self.ensure_one()
        warning = self.warning_id
        if warning and warning.employee_id:
            warning.employee_id.duty_roster_blacklist = True
            warning.status = 'excluded'
            warning.note_from_hr = self.reason