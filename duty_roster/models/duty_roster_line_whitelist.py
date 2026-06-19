from odoo import models, fields, api
from datetime import date

class DutyRosterLineWhitelist(models.Model):
    _name = 'duty.roster.line.whitelist'
    _description = 'Duty Roster Employees (Whitelist)'
    _auto = False 

    employee_id = fields.Many2one('hr.employee', string='Employee')
    roster_id = fields.Many2one('duty.roster', string='Duty Roster')
    project_code = fields.Char(related='employee_id.x_project_code', string='Project Code')
    contract_end_date = fields.Date(related='employee_id.x_contract_end_date', string='Contract End Date')
    submit_month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
    ], string="Submit Month", default=lambda self: str(date.today().month))

    # Additional related fields for export
    x_nik_karyawan = fields.Char(related='employee_id.x_nik_karyawan', store=False)
    x_project_name = fields.Char(related='employee_id.x_project_name', store=False)
    x_region_code = fields.Char(related='employee_id.x_region_code', store=False)
    x_cluster_code = fields.Char(related='employee_id.x_cluster_code', store=False)
    x_sub_cluster = fields.Char(related='employee_id.x_sub_cluster', store=False)
    x_primary_phone = fields.Char(related='employee_id.x_primary_phone', store=False)
    x_secondary_phone = fields.Char(related='employee_id.x_secondary_phone', store=False)
    x_ktp_number = fields.Char(related='employee_id.x_ktp_number', store=False)
    x_sim_type = fields.Selection(related='employee_id.x_sim_type', store=False)
    x_sim_type_2 = fields.Selection(related='employee_id.x_sim_type_2', store=False)
    x_sim_number = fields.Char(related='employee_id.x_sim_number', store=False)
    x_sim_number_2 = fields.Char(related='employee_id.x_sim_number_2', store=False)
    x_account_mateline = fields.Char(related='employee_id.x_account_mateline', store=False)
    x_date_joined = fields.Date(related='employee_id.x_date_joined', store=False)
    x_employee_status = fields.Selection(related='employee_id.x_employee_status', store=False)
    x_pass_id_number = fields.Char(related='employee_id.x_pass_id_number', store=False)
    x_training_k3 = fields.Boolean(related='employee_id.x_training_k3', store=False)
    x_total_site = fields.Integer(related='employee_id.x_total_site', store=False)
    x_sim_expired_date = fields.Date(related='employee_id.x_sim_expired_date', store=False)
    x_sim_expired_date_2 = fields.Date(related='employee_id.x_sim_expired_date_2', store=False)
    x_sm_name = fields.Char(related='employee_id.x_sm_name', store=False)
    x_koordinator_name = fields.Char(related='employee_id.x_koordinator_name', store=False)
    x_designation = fields.Char(related='employee_id.x_designation', store=False)
    x_personal_email = fields.Char(related='employee_id.x_personal_email', store=False)
    x_direct_manager_id = fields.Char(related='employee_id.x_direct_manager_id', store=False)
    x_direct_manager_name = fields.Char(related='employee_id.x_direct_manager_name', store=False)
    x_exit_date = fields.Date(related='employee_id.x_exit_date', store=False)
    x_service_manager_id = fields.Many2one(related='employee_id.x_service_manager_id', store=False)
    x_region_id = fields.Many2one(related='employee_id.x_region_id', store=False)
    # x_position = fields.Selection(related='employee_id.x_position', store=False)
    x_position_job = fields.Many2one(related='employee_id.x_position_job', store=False)
    x_employee_level = fields.Selection(related='employee_id.x_employee_level', store=False)

    state = fields.Selection([
        ('submitted_psm', 'Submitted to PSM'),
        ('approved_psm', 'Approved by PSM')
    ], string='State', readonly=True)

    # x_sub_position = fields.Selection(related='employee_id.x_sub_position', store=False)

    # 🔥 Add status field to match the SQL view column
    status = fields.Selection([
        ('submitted_psm', 'Submitted'),
        ('warning_employee', 'Warning Employee'),
    ], string='Status', readonly=True)

    def init(self):
        self.env.cr.execute("DROP VIEW IF EXISTS duty_roster_line_whitelist CASCADE")
        self.env.cr.execute("""
            CREATE VIEW duty_roster_line_whitelist AS (
                SELECT 
                    l.id as id,
                    l.employee_id,
                    l.roster_id,
                    w.status,
                    r.submit_month,
                    e.x_nik_karyawan as x_nik_karyawan,
                    e.x_project_code as x_project_code,
                    e.x_project_name as x_project_name,
                    e.x_region_code as x_region_code,
                    e.x_cluster_code as x_cluster_code,
                    e.x_sub_cluster as x_sub_cluster,
                    e.x_primary_phone as x_primary_phone,
                    e.x_secondary_phone as x_secondary_phone,
                    e.x_ktp_number as x_ktp_number,
                    e.x_sim_type as x_sim_type,
                    e.x_sim_number as x_sim_number,
                    e.x_account_mateline as x_account_mateline,
                    e.x_date_joined as x_date_joined,
                    e.x_employee_status as x_employee_status,
                    e.x_pass_id_number as x_pass_id_number,
                    e.x_training_k3 as x_training_k3,
                    e.x_total_site as x_total_site,
                    e.x_sim_expired_date as x_sim_expired_date,
                    e.x_sm_name as x_sm_name,
                    e.x_koordinator_name as x_koordinator_name,
                    e.x_designation as x_designation,
                    e.x_personal_email as x_personal_email,
                    e.x_direct_manager_id as x_direct_manager_id,
                    e.x_direct_manager_name as x_direct_manager_name,
                    e.x_exit_date as x_exit_date,
                    e.x_service_manager_id as x_service_manager_id,
                    e.x_region_id as x_region_id,
                    e.x_contract_end_date as x_contract_end_date,
                    e.x_position_job as x_position_job,                            
                    e.x_employee_level as x_employee_level,                            
                    r.state as state                            
                FROM duty_roster_line l
                JOIN duty_roster r ON l.roster_id = r.id
                JOIN hr_employee e ON l.employee_id = e.id
                LEFT JOIN duty_roster_warning w 
                    ON w.employee_id = l.employee_id AND w.roster_id = l.roster_id
                WHERE r.state in ('submitted_psm', 'approved_psm') 
            )
        """)
