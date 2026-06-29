import requests
import base64
import json
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime, timedelta
import logging
import re
import time
from time import perf_counter
from psycopg2 import IntegrityError

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    _sql_constraints = [
        (
            "employee_duty_roaster_unique_x_nik_karyawan",
            "unique(x_nik_karyawan)",
            "NIK Karyawan must be unique.",
        ),
    ]

    x_nik_karyawan = fields.Char("NIK Karyawan")
    x_id_gd = fields.Char("ID GD Karyawan")
    x_parent_id_gd = fields.Char("Parent ID GD Karyawan")
    x_project_code = fields.Char("Project Code")
    x_project_name = fields.Char("Project Name")
    x_cost_center = fields.Selection([
        ('sgna', 'SGNA'),
        ('cogs', 'COGS'),
    ], string="Cost Center", compute="_compute_x_cost_center", store=True)
    x_region_id = fields.Many2one('employee.region', string='Region Name')
    x_region_code = fields.Char("Region Code")
    x_cluster_code = fields.Char("Cluster")
    x_sub_cluster = fields.Char("Sub Cluster")
    x_primary_phone = fields.Char("No. Tlp 1")
    x_secondary_phone = fields.Char("No. Tlp 2")
    x_ktp_number = fields.Char("No KTP")
    x_ktp_photo = fields.Binary("Foto KTP")

    x_sim_type = fields.Selection([
        ('SIM A', 'SIM A'),
        ('SIM B', 'SIM B'),
        ('SIM C', 'SIM C'),
    ], string="Type SIM 1")
    x_sim_number = fields.Char("No. SIM 1")
    x_sim_photo = fields.Binary("Foto SIM 1")
    x_sim_expired_date = fields.Date("SIM Expired Date 1")

    x_sim_type_2 = fields.Selection([
        ('SIM A', 'SIM A'),
        ('SIM B', 'SIM B'),
        ('SIM C', 'SIM C'),
    ], string="Type SIM 2")
    x_sim_number_2 = fields.Char("No. SIM 2")
    x_sim_photo_2 = fields.Binary("Foto SIM 2")
    x_sim_expired_date_2 = fields.Date("SIM Expired Date 2")


    x_account_mateline = fields.Char("Account Mateline/others")
    x_date_joined = fields.Date("Date Join")
    x_employee_status = fields.Selection([
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ], string="Status Karyawan")
    x_employee_status_actual = fields.Selection([
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ], string="Actual Employee Status")
    x_employee_status_actual = fields.Selection([
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ], string="Status Karyawan")
    x_pass_id_number = fields.Char("No. Pass ID")
    x_pass_id_photo = fields.Binary("Foto PASS ID")
    x_training_k3 = fields.Boolean("Training K3")
    x_license_photo = fields.Binary("Foto Lisensi")
    x_total_site = fields.Integer("Total Site")
    x_sm_name = fields.Char("Nama SM")
    x_koordinator_name = fields.Char("Nama Koordinator")
    x_designation = fields.Char("Designation")
    x_personal_email = fields.Char("Personal Email")
    x_direct_manager_id = fields.Char("Direct Manager Employee ID")
    x_direct_manager_name = fields.Char("Direct Manager Name")
    x_exit_date = fields.Date("Date of Exit")
    x_service_manager_id = fields.Many2one(
        'hr.employee',
        string="Service Manager",
        domain="[('x_nik_karyawan', 'in', %s)]" % [
            '1312064', '1315674', '1312054', '1313296', '1327894', '1318020',
            '1320846', '1318062', '1320319', '1312602', '1312073', '1315495',
            '1322800', '1320436', '1312677', '1322702', '1322489', '1312898',
            '1321713', '1317311', '1324935', '1322735', '1312144', '1324257',
            '1323338', '1312884', '1326781', '1326795', '1326737', '1312295',
            '1324332'
        ]
    )
    x_contract_end_date = fields.Date("End of Contract Date")
    x_complete_profile = fields.Boolean("Complete Profile", compute="_compute_complete_profile", store=True)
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
    ], string="Position")
    x_position_job = fields.Many2one(
        'hr.job',
        string="Position",
        related='job_id',
        store=True,
        readonly=False,
    )

    x_sub_position = fields.Selection([
        ('finance', 'Finance'),
    ], string="Sub Position")

    x_employee_level = fields.Selection([
        ('management', 'Management'),
        ('flm', 'FLM'),
    ], string="Employee Level", help="Indicate if the employee is Management or First Line Manager (FLM).")

    duty_roster_blacklist = fields.Boolean(string="Blacklist for Duty Roster")

    x_changed_after_sync = fields.Boolean("Changed After Darwinbox Sync", readonly=True)

    x_changed_fields = fields.Text("Changed Fields After Sync", readonly=True, help="Details of manually changed fields after Darwinbox sync.")


    project_id = fields.Char("Project Id")

    x_company_name = fields.Char("Company Name")
    x_greatday_archive_whitelist = fields.Boolean(
        "GreatDay Archive Whitelist",
        help="If enabled, this employee will not be archived automatically when missing from GreatDay sync results.",
    )

    def _normalize_nik_value(self, vals):
        nik = vals.get("x_nik_karyawan")
        if nik is not None:
            vals["x_nik_karyawan"] = (nik or "").strip() or False
        return vals

    @api.depends('x_project_code')
    def _compute_x_cost_center(self):
        sgna_project_codes = {'HP 00001', 'PP 00001'}
        for rec in self:
            project_code = (rec.x_project_code or '').strip().upper()
            rec.x_cost_center = 'sgna' if project_code in sgna_project_codes else 'cogs'
    
    # @api.onchange('x_position')
    # def _onchange_x_position(self):
    #     for line in self:
    #         if line.x_position != 'admin':
    #             line.x_sub_position = False

    # @api.model
    # def create(self, vals):
    #     if vals.get('x_region_id'):
    #         region = self.env['employee.region'].browse(vals['x_region_id'])
    #         vals['x_region_code'] = region.code
    #     return super().create(vals)

    def _is_external_employee_sync(self):
        return self.env.context.get('greatday_sync') or self.env.context.get('darwinbox_sync')

    def _apply_synced_personal_email_to_work_email(self, vals):
        personal_email = vals.get('x_personal_email')
        if self._is_external_employee_sync() and personal_email:
            vals['work_email'] = personal_email
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._normalize_nik_value(dict(vals)) for vals in vals_list]
        vals_list = [self._apply_synced_personal_email_to_work_email(dict(vals)) for vals in vals_list]
        return super().create(vals_list)

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        args = args or []

        if name:
            # Try searching by NIK first
            employees = self.search([('x_nik_karyawan', operator, name)] + args, limit=limit)
            if employees:
                return employees.name_get()

        # fallback to default behavior
        return super().name_search(name, args, operator, limit)

    def write(self, vals):
        vals = self._normalize_nik_value(dict(vals))
        vals = self._apply_synced_personal_email_to_work_email(dict(vals))
        sync_fields = [
            'x_nik_karyawan', 'name', 'x_project_code', 'x_designation', 'x_personal_email',
            'x_primary_phone', 'x_secondary_phone', 'x_ktp_number', 'x_sim_type', 'x_date_joined',
            'x_employee_status', 'x_direct_manager_id', 'x_direct_manager_name', 'x_exit_date', 'x_contract_end_date'
        ]

        # if vals.get('x_region_id'):
        #     region = self.env['employee.region'].browse(vals['x_region_id'])
        #     vals['x_region_code'] = region.code

        if not self.env.context.get('darwinbox_sync'):
            for rec in self:
                changes = []
                for field_name, new_value in vals.items():
                    if field_name in rec._fields and field_name in sync_fields:
                        old_value = rec[field_name]
                        if isinstance(old_value, models.BaseModel):  # handle relational fields
                            old_value = old_value.id
                        if old_value != new_value:
                            changes.append(
                                f"{field_name}: '{old_value}' -> '{new_value}'"
                            )
                if changes:
                    rec.x_changed_after_sync = True
                    # Append new changes to existing notes, if any
                    existing_notes = rec.x_changed_fields or ""
                    combined_notes = existing_notes + ("\n" if existing_notes else "") + "\n".join(changes)
                    rec.x_changed_fields = combined_notes

        res = super().write(vals)
        return res

    # @api.onchange('x_region_id')
    # def _onchange_region_id(self):
    #     for rec in self:
    #         if rec.x_region_id and rec.x_region_id.code:
    #             rec.x_region_code = rec.x_region_id.code
    #         else:
    #             rec.x_region_code = False

    @api.depends(
        'x_nik_karyawan', 'x_project_code', 'x_project_name',
        # 'x_region_code',
        'x_cluster_code', 
        'x_sub_cluster', 
        'x_primary_phone', 'x_secondary_phone',
        'x_ktp_number', 'x_ktp_photo', 'x_sim_type', 'x_sim_number', 'x_sim_photo',
        'x_account_mateline', 'x_date_joined', 'x_employee_status',
        'x_pass_id_number', 'x_pass_id_photo', 'x_training_k3', 'x_license_photo',
        'x_total_site', 'x_sim_expired_date', 'x_sm_name', 'x_koordinator_name',
        'x_designation', 'x_personal_email', 'x_direct_manager_id',
        'x_direct_manager_name', 'x_service_manager_id',
        'x_region_id', 
        'x_contract_end_date', 'x_position'
    )
    def _compute_complete_profile(self):
        for rec in self:
            rec.x_complete_profile = all([
                rec.x_nik_karyawan,
                rec.x_project_code,
                rec.x_project_name,
                # rec.x_region_code,
                rec.x_cluster_code,
                rec.x_sub_cluster,
                rec.x_primary_phone,
                rec.x_secondary_phone,
                rec.x_ktp_number,
                rec.x_ktp_photo,
                rec.x_sim_type,
                rec.x_sim_number,
                rec.x_sim_photo,
                rec.x_account_mateline,
                rec.x_date_joined,
                rec.x_employee_status,
                rec.x_pass_id_number,
                rec.x_pass_id_photo,
                rec.x_training_k3 is not False,  # Boolean, so check for False explicitly
                rec.x_license_photo,
                rec.x_total_site is not False,   # Integer field
                rec.x_sim_expired_date,
                rec.x_koordinator_name,
                rec.x_designation,
                rec.x_personal_email,
                rec.x_direct_manager_id,
                rec.x_direct_manager_name,
                rec.x_service_manager_id,
                rec.x_position,
                rec.x_region_id,
                rec.x_contract_end_date or None,
            ])


    @api.model
    def sync_darwinbox_employees(self):

        url = 'https://pmt.darwinbox.com/masterapi/employee'
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Basic UE1UX0ludGVybmFsX1VzZXI6ajhobFBmUUg3RjVPZSVEeW8jVjFDYnJxbQ=='
        }
        payload = {
            "api_key": "df4698b5382ec915979ae07b117bd05201ea4c22ff91575311db378ee620d693d2953c5f8d01d4d9de221e7fc36862da75a11d9840c72780b1a3ef8dbd20876e",
            "datasetKey": "f3a4929103132d455242ca1434a73bccd4d2c8cc8c8ffdd24067dd153368452409d07c2e4da3175e16bb6dd01254f81384af039e68a0f7461d5f6e6571974502"
        }

        response = requests.post(url, headers=headers, data=json.dumps(payload))

        if response.status_code != 200:
            raise UserError(f"Darwinbox API call failed: {response.text}")

        result = response.json()

        if result.get("status") != 1:
            raise UserError(f"Failed to sync data: {result.get('message')}")

        employee_data = result.get("employee_data", [])

        # # for emp_data in employee_data:
        # #     nik = emp_data['employee_id']
        # #     employee = self.search([('name', '=', emp_data['full_name'])], limit=1)
        # #     _logger.info(f"employee {employee}")

        # #     related_user = self.env['res.users'].search([('login', '=', nik)], limit=1)

        # #     if related_user:
        # #         user_already_linked = self.search([('user_id', '=', related_user.id), ('id', '!=', employee.id if employee else 0)])
        # #         user_id = related_user.id if not user_already_linked else False
        # #     else:
        # #         user_id = False
        # #     # _logger.info(f"Contract end for {nik}: {emp_data.get('contract_end_date')}")
        # #     vals = {
        # #         'x_nik_karyawan': emp_data['employee_id'],
        # #         'name': emp_data['full_name'],
        # #         'x_project_code': emp_data['assignment_two'],
        # #         'x_designation': emp_data['designation'],
        # #         'x_personal_email': emp_data['personal_email_id'],
        # #         'x_primary_phone': emp_data['primary_mobile_number'],
        # #         'x_secondary_phone': emp_data['personal_mobile_no'],
        # #         'x_ktp_number': emp_data['kartu_tanda_penduduk_(ktp)'],
        # #         'x_sim_type': self._normalize_driving_license(emp_data['driving_license']),
        # #         'x_date_joined': self._parse_darwinbox_date(emp_data['date_of_joining']),
        # #         'x_employee_status': emp_data['employee_status'],
        # #         'x_direct_manager_id': emp_data['direct_manager_employee_id'],
        # #         'x_direct_manager_name': emp_data['direct_manager'],
        # #         'x_exit_date': self._parse_darwinbox_date(emp_data['date_of_exit']),
        # #         'x_contract_end_date': self._parse_darwinbox_date(emp_data['contract_end_date']),
        # #         'user_id': user_id,
        # #     }

        # #     # if employee:
        # #     #     _logger.info(f"update {nik}")
        # #     #     employee.write(vals)
        # #     #     employee.x_changed_after_sync = False
        # #     # else:
        # #     #     _logger.info(f"create {nik}")
        # #     #     new_emp = self.create(vals)
        # #     #     new_emp.x_changed_after_sync = False

        # #     # if employee:
        # #     #     _logger.info(f"🔄 update {nik}")
        # #     #     try:
        # #     #         with self.env.cr.savepoint():
        # #     #             employee.with_context(darwinbox_sync=True).write(vals)
        # #     #             employee.x_changed_after_sync = False
        # #     #             _logger.info(f"✅ SUCCESS update for {nik}")
        # #     #     except Exception as e:
        # #     #         _logger.error(f"❌ ERROR during update for {nik}: {str(e)}")
        # #     # else:
        # #     #     _logger.info(f" create {nik}")
        # #     #     try:
        # #     #         with self.env.cr.savepoint():
        # #     #             new_emp = self.with_context(darwinbox_sync=True).create(vals)
        # #     #             new_emp.x_changed_after_sync = False
        # #     #             _logger.info(f"✅ SUCCESS create for {nik}")
        # #     #     except Exception as e:
        # #     #         _logger.error(f"❌ ERROR during create for {nik}: {str(e)}")

        # #     try:
        # #         with self.env.cr.savepoint():
        # #             _logger.info(f"⏳ Syncing employee: {emp_data['full_name']}")

        # #             employee = self.search([('name', '=', emp_data['full_name'])], limit=1)

        # #             if employee:
        # #                 _logger.info(f"✅ Update employee {employee.name}")
        # #                 employee.with_context(darwinbox_sync=True).write(vals)
        # #                 employee.x_changed_after_sync = False
        # #             else:
        # #                 _logger.info(f"🆕 Creating new employee: {emp_data['full_name']}")
        # #                 new_emp = self.with_context(darwinbox_sync=True).create(vals)
        # #                 new_emp.x_changed_after_sync = False

        # #     except Exception as e:
        # #         _logger.error(f"❌ Error syncing {emp_data.get('full_name')}: {e}")


        ######iniyang benererererer########
        to_create_vals = []
        to_update = []

        for emp_data in employee_data:
            nik = emp_data['employee_id']
            employee = self.search([('name', '=', emp_data['full_name'])], limit=1)

            related_user = self.env['res.users'].search([('login', '=', nik)], limit=1)
            user_already_linked = self.search([('user_id', '=', related_user.id), ('id', '!=', employee.id if employee else 0)]) if related_user else False
            user_id = related_user.id if (related_user and not user_already_linked) else False
            

            vals = {
                'x_nik_karyawan': emp_data['employee_id'],
                'name': emp_data['full_name'],
                # 'x_project_code': emp_data['assignment_two'],
                'x_project_code': self._extract_project_code(emp_data['assignment_two']),
                'x_designation': emp_data['designation'],
                'x_personal_email': emp_data['personal_email_id'],
                'x_primary_phone': emp_data['primary_mobile_number'],
                'x_secondary_phone': emp_data['personal_mobile_no'],
                'x_ktp_number': emp_data['kartu_tanda_penduduk_(ktp)'],
                'x_sim_type': self._normalize_driving_license(emp_data['driving_license']),
                'x_date_joined': self._parse_darwinbox_date(emp_data['date_of_joining']),
                'x_employee_status': emp_data['employee_status'],
                'x_direct_manager_id': emp_data['direct_manager_employee_id'],
                'x_direct_manager_name': emp_data['direct_manager'],
                'x_exit_date': self._parse_darwinbox_date(emp_data['date_of_exit']),
                'x_contract_end_date': self._parse_darwinbox_date(emp_data['contract_end_date']),
                'user_id': user_id,
                'x_changed_after_sync': False,
            }

            if employee:
                to_update.append((employee, vals))
            else:
                to_create_vals.append(vals)

        with self.env.cr.savepoint():
            if to_create_vals:
                self.with_context(darwinbox_sync=True).create(to_create_vals)

            for emp, vals in to_update:
                emp.with_context(darwinbox_sync=True).write(vals)


        return True

    def action_sync_darwinbox(self):
        self.sync_darwinbox_employees()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def _parse_darwinbox_date(self, date_str):
        try:
            return datetime.strptime(date_str, "%d-%m-%Y").date() if date_str else False
        except Exception as e:
            return False
        
    def _normalize_driving_license(self, value):
        if not value:
            return False
        value = value.strip().upper()
        if value in ['A', 'SIM A']:
            return 'SIM A'
        elif value in ['B', 'SIM B']:
            return 'SIM B'
        elif value in ['C', 'SIM C']:
            return 'SIM C'
        else:
            return False  # or raise an error / log as needed
        
    def action_blacklist_employee(self):
        self.ensure_one()
        warning = self.env['duty.roster.warning'].search([('employee_id', '=', self.id)], limit=1)
        if not warning:
            raise UserError("No warning record found for this employee.")

        return {
            'type': 'ir.actions.act_window',
            'name': 'Blacklist Reason',
            'res_model': 'blacklist.reason.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_warning_id': warning.id,
            },
        }
    
    def _extract_project_code(self, assignment):
        """Extract text inside parentheses like (PP 00201)."""
        if assignment:
            match = re.search(r'\((.*?)\)', assignment)
            if match:
                return match.group(1)
        return assignment  # fallback to the full value if not found

    def _get_greatday_sync_state_param_key(self):
        return "employee_duty_roaster.greatday_employee_sync_state"

    def _get_greatday_sync_state(self):
        raw_state = self.env["ir.config_parameter"].sudo().get_param(
            self._get_greatday_sync_state_param_key()
        )
        if not raw_state:
            return {}
        try:
            return json.loads(raw_state)
        except Exception:
            _logger.warning("Invalid GreatDay sync state found, resetting it.")
            self._clear_greatday_sync_state()
            return {}

    def _set_greatday_sync_state(self, state):
        self.env["ir.config_parameter"].sudo().set_param(
            self._get_greatday_sync_state_param_key(),
            json.dumps(state or {}),
        )

    def _clear_greatday_sync_state(self):
        self.env["ir.config_parameter"].sudo().set_param(
            self._get_greatday_sync_state_param_key(),
            False,
        )

    def _get_greatday_page_meta(self, response_data):
        last_page = max(int(response_data.get("totalPage") or 0), 0)
        total_pages = last_page + 1
        return {
            "last_page": last_page,
            "total_pages": total_pages,
        }

    def _trigger_next_greatday_sync_page(self):
        cron = self.env.ref(
            "employee_duty_roaster.ir_cron_daily_greatday_employee_sync",
            raise_if_not_found=False,
        )
        if cron:
            cron._trigger(at=fields.Datetime.now() + timedelta(minutes=1))

    def _get_or_create_greatday_department(self, dept_name):
        if not dept_name:
            return False
        dept = self.env["hr.department"].search([("name", "=", dept_name)], limit=1)
        if not dept:
            dept = self.env["hr.department"].create({"name": dept_name})
        return dept.id

    def _get_or_create_greatday_position(self, pos_name):
        if not pos_name:
            return False
        job = self.env["hr.job"].search([("name", "=", pos_name)], limit=1)
        if not job:
            job = self.env["hr.job"].create({"name": pos_name})
        return job.id

    def _normalize_greatday_cost_code(self, cost_code):
        if not cost_code:
            return False
        return str(cost_code).replace("_", " ").strip()

    def _process_greatday_employee_batch(self, batch, synced_gd_ids=None, synced_niks=None):
        synced_gd_ids = synced_gd_ids if synced_gd_ids is not None else set()
        synced_niks = synced_niks if synced_niks is not None else set()
        to_create = []

        for emp in batch:
            nik = emp.get("empNo")
            id_gd = emp.get("empId")
            parent_id_gd = emp.get("spvParent")
            fullname = (emp.get("fullName") or "").strip()

            if not nik or not fullname:
                continue

            if id_gd:
                synced_gd_ids.add(str(id_gd))
            synced_niks.add(str(nik))

            employee = self.search([("x_nik_karyawan", "=", nik)], limit=1)

            dept_name = emp.get("deptNameEn")
            dept_id = self._get_or_create_greatday_department(dept_name)

            pos_name = emp.get("posNameEn") or dept_name
            job_id = self._get_or_create_greatday_position(pos_name)

            vals = {
                "x_nik_karyawan": nik,
                "x_id_gd": id_gd,
                "x_parent_id_gd": parent_id_gd,
                "name": fullname,
                "x_personal_email": emp.get("email"),
                "x_primary_phone": emp.get("phone"),
                "x_date_joined": self.env["hr.greatday.connector"]._parse_date(emp.get("employmentStartDate")),
                "x_exit_date": self.env["hr.greatday.connector"]._parse_date(emp.get("employmentEndDate")),
                "x_contract_end_date": self.env["hr.greatday.connector"]._parse_date(emp.get("employmentEndDate")),
                "x_project_code": self._normalize_greatday_cost_code(emp.get("costCode")),
                "x_project_name": emp.get("customfield4"),
                "department_id": dept_id,
                "job_id": job_id,
                "x_position_job": job_id,
                "x_region_code": emp.get("customfield2"),
                "x_employee_level": "management" if emp.get("customfield1") == "Management" else "flm",
                "x_employee_status": "Active",
                "x_employee_status_actual": "Active",
                "active": True,
                "x_changed_after_sync": False,
                "x_company_name": emp.get("companyName"),
            }

            if employee:
                employee.with_context(greatday_sync=True).write(vals)
            else:
                to_create.append(vals)

        if to_create:
            self.with_context(greatday_sync=True).create(to_create)

        return {
            "processed": len(batch or []),
            "synced_gd_ids": synced_gd_ids,
            "synced_niks": synced_niks,
            "created": len(to_create),
        }

    def _archive_missing_greatday_employees(self, synced_gd_ids, synced_niks):
        archived_employees = self.search([
            ("x_id_gd", "!=", False),
            "|",
            ("active", "=", True),
            ("x_employee_status", "=", "Active"),
        ])

        employees_to_archive = archived_employees.filtered(
            lambda emp: (
                (str(emp.x_id_gd) not in synced_gd_ids)
                and (not emp.x_nik_karyawan or str(emp.x_nik_karyawan) not in synced_niks)
                and not emp.x_greatday_archive_whitelist
            )
        )
        whitelisted_employees = archived_employees.filtered(
            lambda emp: (
                (str(emp.x_id_gd) not in synced_gd_ids)
                and (not emp.x_nik_karyawan or str(emp.x_nik_karyawan) not in synced_niks)
                and emp.x_greatday_archive_whitelist
            )
        )
        if employees_to_archive:
            employees_to_archive.with_context(greatday_sync=True).write({
                "active": False,
                "x_employee_status": "Inactive",
                "x_employee_status_actual": "Inactive",
            })
            _logger.info(
                "📦 Archived %s employees not returned by GreatDay active employee API",
                len(employees_to_archive),
            )
        if whitelisted_employees:
            _logger.info(
                "🛡️ Skipped archiving %s whitelisted employees missing from GreatDay active employee API",
                len(whitelisted_employees),
            )

        return {
            "archived_count": len(employees_to_archive),
            "whitelisted_count": len(whitelisted_employees),
        }
    

    def sync_employees_from_greatday(self):
        Connector = self.env["hr.greatday.connector"]

        first_data = Connector.fetch_employees(page=0, limit=100)
        page_meta = self._get_greatday_page_meta(first_data)
        last_page = page_meta["last_page"]
        total_pages = page_meta["total_pages"]
        _logger.info(f"🔁 Sync GreatDay Employees — Total Pages: {total_pages}")
        synced_gd_ids = set()
        synced_niks = set()

        # # ✅ First page
        self._process_greatday_employee_batch(
            first_data.get("data", []),
            synced_gd_ids=synced_gd_ids,
            synced_niks=synced_niks,
        )

        _logger.warning(f"total pages -----> {total_pages}")

        # ✅ Remaining pages
        for p in range(1, last_page + 1):
            _logger.info(f"📌 Syncing GreatDay Page {p + 1}/{total_pages}")
            page_data = Connector.fetch_employees(page=p, limit=100)
            self._process_greatday_employee_batch(
                page_data.get("data", []),
                synced_gd_ids=synced_gd_ids,
                synced_niks=synced_niks,
            )

        self._archive_missing_greatday_employees(synced_gd_ids, synced_niks)

        _logger.info("✅ GreatDayHR Sync Completed")
        return True


    def action_sync_employees_greatday(self):
        self.sync_employees_from_greatday()
        return {
            "type": "ir.actions.client",
            "tag": "reload",
        }

    def cron_sync_employees_from_greatday_by_page(self, limit=100):
        connector = self.env["hr.greatday.connector"]
        state = self._get_greatday_sync_state()
        total_pages = max(int(state.get("total_pages") or 0), 0)
        last_page = max(int(state.get("last_page") or (total_pages - 1 if total_pages else 0)), 0)
        next_page = int(state.get("next_page") or 0)
        synced_gd_ids = set(state.get("synced_gd_ids") or [])
        synced_niks = set(state.get("synced_niks") or [])

        if not state:
            first_data = connector.fetch_employees(page=0, limit=limit)
            page_meta = self._get_greatday_page_meta(first_data)
            last_page = page_meta["last_page"]
            total_pages = page_meta["total_pages"]
            self._process_greatday_employee_batch(
                first_data.get("data", []),
                synced_gd_ids=synced_gd_ids,
                synced_niks=synced_niks,
            )
            processed_page = 1

            if last_page <= 0:
                archive_info = self._archive_missing_greatday_employees(synced_gd_ids, synced_niks)
                self._clear_greatday_sync_state()
                return {
                    "completed": True,
                    "processed_page": processed_page,
                    "total_pages": total_pages,
                    **archive_info,
                }

            self._set_greatday_sync_state({
                "last_page": last_page,
                "total_pages": total_pages,
                "next_page": 1,
                "synced_gd_ids": sorted(synced_gd_ids),
                "synced_niks": sorted(synced_niks),
                "limit": limit,
            })
            self._trigger_next_greatday_sync_page()
            return {
                "completed": False,
                "processed_page": processed_page,
                "total_pages": total_pages,
            }

        page_data = connector.fetch_employees(page=next_page, limit=limit)
        self._process_greatday_employee_batch(
            page_data.get("data", []),
            synced_gd_ids=synced_gd_ids,
            synced_niks=synced_niks,
        )

        processed_page = next_page + 1
        next_page += 1

        if next_page > last_page:
            archive_info = self._archive_missing_greatday_employees(synced_gd_ids, synced_niks)
            self._clear_greatday_sync_state()
            return {
                "completed": True,
                "processed_page": processed_page,
                "total_pages": total_pages,
                **archive_info,
            }

        self._set_greatday_sync_state({
            "last_page": last_page,
            "total_pages": total_pages,
            "next_page": next_page,
            "synced_gd_ids": sorted(synced_gd_ids),
            "synced_niks": sorted(synced_niks),
            "limit": limit,
        })
        self._trigger_next_greatday_sync_page()
        return {
            "completed": False,
            "processed_page": processed_page,
            "total_pages": total_pages,
        }

    def action_update_parent_id_from_greatday(self):
        for emp in self.search([]):
            if emp.x_parent_id_gd:
                parent_emp = self.search([('x_id_gd', '=', emp.x_parent_id_gd)], limit=1)
                if parent_emp:
                    emp.parent_id = parent_emp.id
        return True
    
    # def action_sync_employees_user(self):
    #     to_create_vals = []
    #     to_update = []

    #     employee_data = self.env['hr.employee'].sudo().search([
    #         ('x_nik_karyawan', '!=', False),
    #         ('x_employee_status', '=', 'Active'),
    #         ('active', '=', True),
    #         ('x_employee_status_actual', '=', 'Active')
    #     ])

    #     for emp_data in employee_data:
    #         nik = emp_data['x_nik_karyawan']

    #         employee = self.search([('name', '=', emp_data['name'])], limit=1)

    #         related_user = self.env['res.users'].search([('login', '=', nik)], limit=1)
    #         user_already_linked = self.search([('user_id', '=', related_user.id), ('id', '!=', employee.id if employee else 0)]) if related_user else False
    #         user_id = related_user.id if (related_user and not user_already_linked) else False
            
    #         vals = {
    #             'user_id': user_id,
    #         }

    #         if employee:
    #             to_update.append((employee, vals))
    #         else:
    #             to_create_vals.append(vals)

    #     return True
    
    # def action_sync_employees_user(self):
    #     employees = self.env['hr.employee'].sudo().search([
    #         ('x_nik_karyawan', '!=', False)
    #     ])

    #     updated = 0
    #     skipped = 0

    #     for emp in employees:
    #         nik = emp.x_nik_karyawan.strip()

    #         # 1️⃣ Find user by login = NIK
    #         user = self.env['res.users'].search([
    #             ('login', '=', nik)
    #         ], limit=1)

    #         if not user:
    #             skipped += 1
    #             continue

    #         # 2️⃣ Prevent one user linked to multiple employees
    #         already_linked = self.env['hr.employee'].search([
    #             ('user_id', '=', user.id),
    #             ('id', '!=', emp.id)
    #         ], limit=1)

    #         if already_linked:
    #             skipped += 1
    #             continue

    #         # 3️⃣ Link user to employee
    #         if emp.user_id != user:
    #             emp.user_id = user.id
    #             updated += 1

    #     _logger.info(
    #         "✅ Employee–User sync finished | Updated: %s | Skipped: %s",
    #         updated, skipped
    #     )

    #     return True






    # def action_sync_employees_user(self):
    #     employees = self.env['hr.employee'].sudo().search([
    #         ('user_id', '=', False),
    #         ('x_nik_karyawan', '!=', False),
    #         ('x_employee_status', '=', 'Active'),
    #         ('x_employee_status_actual', '=', 'Active'),
    #         ('active', '=', True),
    #         ('x_id_gd', '!=', False),
    #     ])

    #     # employees = self.env['hr.employee'].sudo().search([
    #     #     ('id', '=', 22072)
    #     # ])

    #     users = []

    #     for emp in employees:
    #         nik = emp.x_nik_karyawan.strip()

    #         user = self.env['res.users'].search([
    #             ('login', '=', nik)
    #         ], limit=1)

    #         if not user:
    #             continue
    #         if emp.user_id:
    #             continue

    #         users.append(user.user_id)

    #         if emp.user_id and emp.user_id != user:
    #             raise UserError(
    #                 f"Employee {emp.name} already linked to another user: {emp.user_id.login}"
    #             )



    #         conflict_emps = self.env['hr.employee'].sudo().search([
    #             ('user_id', '=', user.id),
    #             ('company_id', '=', emp.company_id.id),
    #             ('id', '!=', emp.id),
    #         ])

    #         if conflict_emps:
    #             _logger.warning(
    #                 "⚠️ Unlinking user %s from employees: %s",
    #                 user.login,
    #                 conflict_emps.mapped('name')
    #             )
    #             conflict_emps.write({'user_id': False})

    #         # ✅ Now safe to assign
    #         # emp.user_id = user.id

            

            
    #         emp.write({'user_id': user.id})
    #         # raise UserError(emp.x_nik_karyawan+' ------ '+user.id)
    #         # raise UserError(f"dfsdfsdf{emp.x_nik_karyawan} sdfsdfsd {user.id} aliiii {bukit}")


    #         # try:
    #         #     emp.write({'user_id': user.id})
    #         # except Exception as e:
    #         #     raise UserError(f"{e} ------ {emp.x_nik_karyawan} ---potolor--- {emp.id} ------- {user.id} -------- {user.login}")
                


    #     # raise UserError(str(users))



    #     # raise UserError(ggwp)

    #     return True

    def action_sync_employees_user(self):
        employees = self.env['hr.employee'].sudo().search([
            ('user_id', '=', False),
            ('x_nik_karyawan', '!=', False),
            ('x_employee_status', '=', 'Active'),
            ('x_employee_status_actual', '=', 'Active'),
            ('active', '=', True),
            ('x_id_gd', '!=', False),
        ])

        errors = []

        for emp in employees:
            nik = emp.x_nik_karyawan.strip()

            user = self.env['res.users'].sudo().search([
                ('login', '=', nik)
            ], limit=1)

            if not user:
                continue

            try:
                with self.env.cr.savepoint():

                    # -------------------------------------------------
                    # 🔥 STEP 1: UNLINK USER FROM ALL ARCHIVED EMPLOYEES
                    # -------------------------------------------------
                    archived_emps = self.env['hr.employee'].sudo().search([
                        ('user_id', '=', user.id),
                        ('company_id', '=', emp.company_id.id),
                        ('active', '=', False),
                    ])

                    if archived_emps:
                        _logger.warning(
                            "🧹 Unlinking user %s from archived employees: %s",
                            user.login,
                            archived_emps.ids,
                        )
                        archived_emps.write({'user_id': False})

                    # -------------------------------------------------
                    # 🔥 STEP 2: UNLINK USER FROM OTHER ACTIVE EMPLOYEES
                    # -------------------------------------------------
                    conflict_emps = self.env['hr.employee'].sudo().search([
                        ('user_id', '=', user.id),
                        ('company_id', '=', emp.company_id.id),
                        ('id', '!=', emp.id),
                    ])

                    if conflict_emps:
                        _logger.warning(
                            "⚠️ User %s linked to other active employees: %s → unlinking",
                            user.login,
                            conflict_emps.ids,
                        )
                        conflict_emps.write({'user_id': False})

                    # -------------------------------------------------
                    # 🔥 STEP 3: FORCE FLUSH (VERY IMPORTANT)
                    # -------------------------------------------------
                    self.env.cr.flush()

                    # -------------------------------------------------
                    # 🔥 STEP 4: SAFE ASSIGN
                    # -------------------------------------------------
                    emp.write({'user_id': user.id})

            except IntegrityError:
                self.env.cr.rollback()
                errors.append(
                    f"Employee ID={emp.id}, NIK={emp.x_nik_karyawan}, User={user.login}"
                )

        if errors:
            raise UserError(
                "❌ Failed to link some employees due to duplicate user/company:\n\n"
                + "\n".join(errors)
            )

        return True

    # def action_create_user_from_employee(self):
    #     """
    #     Create Odoo user for active employee using:
    #     - login  = x_nik_karyawan
    #     - name   = employee name
    #     - pwd    = PmT2025#
    #     """

    #     default_password = "PmT2025#"
    #     created = []
    #     skipped = []

    #     for emp in self:
    #         # ----------------------------
    #         # VALIDATION
    #         # ----------------------------
    #         if not emp.active:
    #             skipped.append(f"{emp.name} (inactive)")
    #             continue

    #         if emp.user_id:
    #             skipped.append(f"{emp.name} (already has user)")
    #             continue

    #         if not emp.x_nik_karyawan:
    #             skipped.append(f"{emp.name} (no NIK)")
    #             continue

    #         login = emp.x_nik_karyawan.strip()

    #         # ----------------------------
    #         # CHECK EXISTING USER
    #         # ----------------------------
    #         user = self.env['res.users'].sudo().search([
    #             ('login', '=', login)
    #         ], limit=1)

    #         if user:
    #             # Link existing user
    #             emp.user_id = user.id
    #             skipped.append(f"{emp.name} (user existed, linked)")
    #             continue

    #         # ----------------------------
    #         # CREATE USER
    #         # ----------------------------
    #         try:
    #             with self.env.cr.savepoint():
    #                 user_vals = {
    #                     'name': emp.name,
    #                     'login': login,
    #                     'password': default_password,
    #                     'company_id': emp.company_id.id,
    #                     'company_ids': [(6, 0, [emp.company_id.id])],
    #                     'groups_id': [(6, 0, [
    #                         self.env.ref('base.group_user').id
    #                     ])],
    #                 }

    #                 user = self.env['res.users'].sudo().create(user_vals)

    #                 # Link user to employee
    #                 emp.user_id = user.id

    #                 created.append(emp.name)

    #         except Exception as e:
    #             _logger.error("❌ Failed create user for %s: %s", emp.name, e)
    #             skipped.append(f"{emp.name} (error)")

    #     # ----------------------------
    #     # RESULT MESSAGE
    #     # ----------------------------
    #     message = ""
    #     if created:
    #         message += "✅ Users created:\n" + "\n".join(created) + "\n\n"
    #     if skipped:
    #         message += "⚠️ Skipped:\n" + "\n".join(skipped)

    #     if not message:
    #         message = "Nothing to process."

    #     return {
    #         "type": "ir.actions.client",
    #         "tag": "display_notification",
    #         "params": {
    #             "title": _("Create User Result"),
    #             "message": message,
    #             "sticky": True,
    #             "type": "success",
    #         },
    #     }

    def action_create_users_for_all_employees(self):
        employees = self.env["hr.employee"].sudo().search([
            ("user_id", "=", False),
            ("x_nik_karyawan", "!=", False),
            ("active", "=", True),
        ])

        Users = self.env["res.users"].sudo()

        created = 0
        linked = 0
        skipped = []

        for emp in employees:
            nik = emp.x_nik_karyawan.strip()

            user = Users.search([("login", "=", nik)], limit=1)

            try:
                with self.env.cr.savepoint():

                    if not user:
                        user = Users.create({
                            "name": emp.name,
                            "login": nik,
                            "password": "PmT2025#",
                            "company_id": emp.company_id.id,
                            "company_ids": [(6, 0, [emp.company_id.id])],
                        })
                        created += 1

                    # ⚠️ THIS IS WHERE CONSTRAINT MAY FAIL
                    emp.write({"user_id": user.id})
                    linked += 1

            except Exception as e:
                _logger.warning(
                    "⏭️ SKIPPED employee %s (ID %s, NIK %s): %s",
                    emp.name, emp.id, emp.x_nik_karyawan, str(e)
                )
                skipped.append(
                    f"{emp.name} (ID {emp.id}, NIK {emp.x_nik_karyawan})"
                )
                continue

        # 🔔 RESULT
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("User Sync Finished"),
                "message": _(
                    "✔ Created users: %s\n"
                    "🔗 Linked employees: %s\n"
                    "⏭️ Skipped: %s"
                ) % (created, linked, len(skipped)),
                "type": "success",
                "sticky": False,
            },
        }

    def _log_greatday_sync_step(self, transaction_type, status_state, response, started_at, payload=None, status_code="200"):
        self.env["hr.greatday.log"].sudo().create({
            "transaction_type": transaction_type,
            "status_code": str(status_code),
            "status_state": status_state,
            "payload": json.dumps(payload or {}),
            "response": response,
            "workflow_model": "hr.employee",
            "workflow_res_id": 0,
            "duration_seconds": round(perf_counter() - started_at, 2),
        })

    @api.model
    def cron_run_daily_greatday_employee_sync(self):
        started_at = perf_counter()
        try:
            sync_result = self.cron_sync_employees_from_greatday_by_page()
            if sync_result.get("completed"):
                response = _(
                    "GreatDay employee sync completed page %(page)s/%(total)s."
                ) % {
                    "page": sync_result.get("processed_page"),
                    "total": sync_result.get("total_pages"),
                }
            else:
                response = _(
                    "GreatDay employee sync processed page %(page)s/%(total)s. Next page has been scheduled automatically."
                ) % {
                    "page": sync_result.get("processed_page"),
                    "total": sync_result.get("total_pages"),
                }

            self._log_greatday_sync_step(
                transaction_type="SYNC_EMPLOYEES_GREATDAY",
                status_state="success",
                response=response,
                started_at=started_at,
                payload=sync_result,
            )
        except Exception as exc:
            self._log_greatday_sync_step(
                transaction_type="SYNC_EMPLOYEES_GREATDAY",
                status_state="failed",
                response=str(exc),
                started_at=started_at,
                status_code=getattr(exc, "status_code", "500"),
            )
            raise

        if not sync_result.get("completed"):
            return True

        steps = [
            ("UPDATE_PARENT_FROM_GREATDAY", self.action_update_parent_id_from_greatday),
            ("SYNC_EMPLOYEES_USER", self.action_sync_employees_user),
            ("CREATE_USERS_FOR_ALL_EMPLOYEES", self.action_create_users_for_all_employees),
        ]

        for transaction_type, func in steps:
            started_at = perf_counter()
            try:
                result = func()
                response = "Completed successfully"
                if isinstance(result, dict):
                    response = result.get("params", {}).get("message", response)
                self._log_greatday_sync_step(
                    transaction_type=transaction_type,
                    status_state="success",
                    response=response,
                    started_at=started_at,
                )
            except Exception as exc:
                self._log_greatday_sync_step(
                    transaction_type=transaction_type,
                    status_state="failed",
                    response=str(exc),
                    started_at=started_at,
                    status_code=getattr(exc, "status_code", "500"),
                )
                raise

        return True
