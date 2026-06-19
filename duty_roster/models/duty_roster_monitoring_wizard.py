from odoo import models, fields, api
from datetime import date
import logging

_logger = logging.getLogger(__name__)

class DutyRosterMonitoringWizard(models.TransientModel):
    _name = 'duty.roster.monitoring.wizard'
    _description = 'Duty Roster Monitoring Wizard'

    line_ids = fields.One2many('duty.roster.monitoring', 'wizard_id', string="Lines")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        lines_data = []
        year = date.today().year

        # Get all Service Managers
        sm_group = self.env.ref('duty_roster.duty_roster_sm_role')
        sm_employees = sm_group.users.mapped('employee_id').filtered(lambda e: e)

        for sm in sm_employees:
            line_vals = {'service_manager_id': sm.id}

            # Loop over months 1-12
            for month in range(1, 13):
                month_field = date(1900, month, 1).strftime('%B').lower()  # e.g., 'january'
                field_name = month_field  # matches field name: january, february, etc.

                # Search duty roster for SM in given month & year
                roster = self.env['duty.roster'].search([
                    ('employee_id', '=', sm.id),
                    ('submit_month', '=', str(month)),
                    ('date', '>=', f'{year}-01-01'),
                    ('date', '<=', f'{year}-12-31'),
                    ('state', '=', 'submitted_psm'),
                ], limit=1, order='date desc')
                
                line_vals[field_name] = roster.date if roster else False

            lines_data.append((0, 0, line_vals))

        res['line_ids'] = lines_data
        return res