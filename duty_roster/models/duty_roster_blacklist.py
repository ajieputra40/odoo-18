from odoo import models, fields, api

class DutyRosterBlacklist(models.Model):
    _name = 'duty.roster.blacklist'
    _auto = False
    _description = 'Blacklist Employees for Duty Roster'

    employee_id = fields.Many2one('hr.employee', string='Employee', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS duty_roster_blacklist;
        """)

        self.env.cr.execute("""
            CREATE OR REPLACE VIEW duty_roster_blacklist AS (
                SELECT
                    e.id AS id,
                    e.id AS employee_id,
                    e.name AS name,
                    e.duty_roster_blacklist AS duty_roster_blacklist,
                    e.x_nik_karyawan AS x_nik_karyawan,
                    e.x_project_code AS x_project_code
                FROM hr_employee e
                WHERE e.duty_roster_blacklist IS TRUE
            )
        """)