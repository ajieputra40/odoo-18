from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class DutyRosterLine(models.Model):
    _name = 'duty.roster.line'
    _description = 'Duty Roster Line'

    roster_id = fields.Many2one('duty.roster', string='Duty Roster', ondelete='cascade', required=True)
    # employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    # employee_id = fields.Many2one(
    #     'hr.employee',
    #     string='Employee',
    #     domain=[('x_project_code', '=', False)]
    # )
    # employee_id = fields.Many2one(
    #     'hr.employee',
    #     string='Employee'
    # )
    # employee_id = fields.Many2one(
    #     'hr.employee',
    #     string='Employee',
    #     domain=lambda self: [
    #         ('x_service_manager_id', '!=', '1')
    #     ]
    # )

    # def _search_employee_id(self, operator, value):
    #     Employee = self.env['hr.employee']
    #     domain = [('x_nik_karyawan', operator, value)]
    #     employees = Employee.search(domain)
    #     return [('employee_id', 'in', employees.ids)]

    # _sql_constraints = []  # Ensure this exists

    # _employee_id_search = _search_employee_id

    # employee_id = fields.Many2one(
    #     'hr.employee',
    #     string='Employee',
    #     required=True,
    #     domain=lambda self: [('x_project_code', '=', self.env.user.employee_id.x_project_code)],
    #     # 👇👇 Add custom search method
    #     search='_employee_id_search',
    # )

    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        required=True,
        domain=lambda self: [('duty_roster_blacklist', '!=', True)],
        # 👇👇 Add custom search method
        search='_employee_id_search',
    )
    

    x_nik_karyawan = fields.Char(string="NIK Karyawan", readonly=True)
    x_project_code = fields.Char(string="Project Code", readonly=True)
    x_project_name = fields.Char(string="Project Name", readonly=True)
    x_region_code = fields.Char("Region Code", readonly=True)
    x_cluster_code = fields.Char("Cluster Code")
    x_sub_cluster = fields.Char("Sub Cluster")
    x_primary_phone = fields.Char(string="No. Tlp 1", readonly=True)
    x_secondary_phone = fields.Char(string="No. Tlp 2", readonly=True)
    x_ktp_number = fields.Char(string="No KTP", readonly=True)
    x_ktp_photo = fields.Binary(string="Foto KTP", readonly=True)

    x_sim_type = fields.Selection([
        ('SIM A', 'SIM A'),
        ('SIM B', 'SIM B'),
        ('SIM C', 'SIM C'),
    ], string="Type SIM 1", readonly=True)
    x_sim_number = fields.Char(string="No. SIM 1", readonly=True)
    x_sim_photo = fields.Binary(string="Foto SIM 1", readonly=True)
    x_sim_expired_date = fields.Date(string="SIM Expired Date 1", readonly=True)

    x_sim_type_2 = fields.Selection([
        ('SIM A', 'SIM A'),
        ('SIM B', 'SIM B'),
        ('SIM C', 'SIM C'),
    ], string="Type SIM 2", readonly=True)
    x_sim_number_2 = fields.Char(string="No. SIM 2", readonly=True)
    x_sim_photo_2 = fields.Binary(string="Foto SIM 2", readonly=True)
    x_sim_expired_date_2 = fields.Date(string="SIM Expired Date 2", readonly=True)

    x_account_mateline = fields.Char(string="Account Mateline/others", readonly=True)
    x_date_joined = fields.Date(string="Date Join", readonly=True)
    x_employee_status = fields.Selection([
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ], string="Status Karyawan", readonly=True)
    x_employee_status_actual = fields.Selection([
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ], string="Status Karyawan Aktual")
    x_pass_id_number = fields.Char(string="No. Pass ID", readonly=True)
    x_pass_id_photo = fields.Binary(string="Foto PASS ID", readonly=True)
    x_training_k3 = fields.Boolean(string="Training K3", readonly=True)
    x_license_photo = fields.Binary(string="Foto Lisensi", readonly=True)
    x_total_site = fields.Integer(string="Total Site", readonly=True)
    x_sm_name = fields.Char(string="Nama SM", readonly=True)
    x_koordinator_name = fields.Char(string="Nama Koordinator", readonly=True)
    x_designation = fields.Char(string="Designation", readonly=True)
    x_personal_email = fields.Char(string="Personal Email", readonly=True)
    x_direct_manager_id = fields.Char(string="Direct Manager Employee ID", readonly=True)
    x_direct_manager_name = fields.Char(string="Direct Manager Name", readonly=True)
    x_exit_date = fields.Date(string="Date of Exit", readonly=True)
    x_service_manager_id = fields.Many2one('hr.employee', string="Service Manager", readonly=True)
    x_region_id = fields.Many2one('employee.region', string="Region", readonly=True)
    x_contract_end_date = fields.Date(string="End of Contract Date", readonly=True)
    x_complete_profile = fields.Boolean(string="Complete Profile", readonly=True)
    x_position = fields.Selection([
        ('te', 'TE'),
        ('cme', 'CME'),
        ('rectification', 'Rectification'),
        ('admin', 'Admin'),
        ('koordinator', 'Koordinator'),
        ('rts', 'RTS'),
        ('jointer', 'Jointer'),
        ('helper', 'Helper'),
        ('engineer_power', 'Engineer Power'),
        ('shift_manager', 'Shift Manager'),
        ('toc', 'TOC'),
        ('noc', 'NOC'),
        ('helpdesk', 'Helpdesk'),
        ('osm', 'OSM'),
        ('ip_engineer', 'IP Engineer'),
        ('bos', 'BOS'),
        ('others', 'Others'),
    ], string="Position")
    x_position_job = fields.Many2one('hr.job', string="Position")

    x_sub_position = fields.Selection([
        ('finance', 'Finance'),
    ], string="Sub Position")

    # @api.onchange('x_position')
    # def _onchange_x_position(self):
    #     for line in self:
    #         if line.x_position != 'admin':
    #             line.x_sub_position = False

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super().fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        user = self.env.user
        if user.employee_id and user.employee_id.x_project_code:
            project_code = user.employee_id.x_project_code
            # employee_ids = self.env['hr.employee'].search([
            #     ('x_project_code', '=', project_code),
            #     ('duty_roster_blacklist', '!=', True)
            # ]).ids

            employee_ids = self.env['hr.employee'].search([
                ('x_service_manager_id', '=', self.env.user.employee_id.id),
                ('duty_roster_blacklist', '!=', True)
            ]).ids

            if 'fields' in res and 'employee_id' in res['fields']:
                res['fields']['employee_id']['domain'] = [('id', 'in', employee_ids)]
        return res
    
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        user = self.env.user
        if user.employee_id and user.employee_id.x_project_code:
            args += [('x_project_code', '=', user.employee_id.x_project_code)]
        return self.env['hr.employee'].search(args, limit=limit).name_get()

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        for line in self:
            emp = line.employee_id
            if emp:
                line.update({
                    'x_nik_karyawan': emp.x_nik_karyawan,
                    'x_project_code': emp.x_project_code,
                    'x_project_name': emp.x_project_name,
                    'x_region_code': emp.x_region_code,
                    'x_cluster_code': emp.x_cluster_code,
                    'x_sub_cluster': emp.x_sub_cluster,
                    'x_primary_phone': emp.x_primary_phone,
                    'x_secondary_phone': emp.x_secondary_phone,
                    'x_ktp_number': emp.x_ktp_number,
                    'x_ktp_photo': emp.x_ktp_photo,
                    'x_sim_type': emp.x_sim_type,
                    'x_sim_number': emp.x_sim_number,
                    'x_sim_photo': emp.x_sim_photo,
                    'x_account_mateline': emp.x_account_mateline,
                    'x_date_joined': emp.x_date_joined,
                    'x_employee_status': emp.x_employee_status,
                    'x_pass_id_number': emp.x_pass_id_number,
                    'x_pass_id_photo': emp.x_pass_id_photo,
                    'x_training_k3': emp.x_training_k3,
                    'x_license_photo': emp.x_license_photo,
                    'x_total_site': emp.x_total_site,
                    'x_sim_expired_date': emp.x_sim_expired_date,
                    'x_sm_name': emp.x_sm_name,
                    'x_koordinator_name': emp.x_koordinator_name,
                    'x_designation': emp.x_designation,
                    'x_personal_email': emp.x_personal_email,
                    'x_direct_manager_id': emp.x_direct_manager_id,
                    'x_direct_manager_name': emp.x_direct_manager_name,
                    'x_exit_date': emp.x_exit_date,
                    'x_service_manager_id': emp.x_service_manager_id,
                    'x_region_id': emp.x_region_id.id,
                    'x_contract_end_date': emp.x_contract_end_date or None,
                    'x_complete_profile': emp.x_complete_profile,
                    'x_position': emp.x_position,
                    'x_position_job': emp.x_position_job.id if emp.x_position_job else False,
                    'x_sub_position': emp.x_sub_position,
                })


    @api.model
    def create(self, vals):
        if vals.get('employee_id'):
            employee = self.env['hr.employee'].browse(vals['employee_id'])
            vals.update({
                'x_nik_karyawan': employee.x_nik_karyawan,
                'x_project_code': employee.x_project_code,
                'x_project_name': employee.x_project_name,
                'x_region_code': employee.x_region_code,
                'x_cluster_code': employee.x_cluster_code,
                'x_primary_phone': employee.x_primary_phone,
                'x_employee_status': employee.x_employee_status,
                'x_complete_profile': employee.x_complete_profile,
                'x_position': employee.x_position,
                'x_position_job': employee.x_position_job.id if employee.x_position_job else False,
                'x_sub_position': employee.x_sub_position,
            })
        return super().create(vals)

    def write(self, vals):
        if 'employee_id' in vals:
            employee = self.env['hr.employee'].browse(vals['employee_id'])
            vals.update({
                'x_nik_karyawan': employee.x_nik_karyawan,
                'x_project_code': employee.x_project_code,
                'x_project_name': employee.x_project_name,
                'x_region_code': employee.x_region_code,
                'x_cluster_code': employee.x_cluster_code,
                'x_primary_phone': employee.x_primary_phone,
                'x_employee_status': employee.x_employee_status,
                'x_complete_profile': employee.x_complete_profile,
                'x_position': employee.x_position,
                'x_position_job': employee.x_position_job.id if employee.x_position_job else False,
                'x_sub_position': employee.x_sub_position,
            })
        return super().write(vals)