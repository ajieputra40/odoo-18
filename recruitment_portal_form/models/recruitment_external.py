from odoo import models, fields, api
import requests
import json
import logging
from odoo.exceptions import UserError, ValidationError
import re

_logger = logging.getLogger(__name__)

class HrRecruitmentExternal(models.Model):
    _name = 'hr.recruitment.external'
    _description = 'External Recruitment Form'

    _MARITAL_STATUS_SELECTION = [
        ('single', 'Lajang'),
        ('married', 'Menikah'),
        ('divorced', 'Cerai'),
        ('widowed', 'Janda / Duda'),
    ]

    _EMERGENCY_RELATION_SELECTION = [
        ('ayah', 'Ayah'),
        ('ibu', 'Ibu'),
        ('suami_istri', 'Suami / Istri'),
        ('saudara_kandung', 'Saudara Kandung'),
        ('anak', 'Anak'),
        ('kerabat', 'Kerabat'),
        ('lainnya', 'Lainnya'),
    ]

    _EDUCATION_SELECTION = [
        ('sd', 'SD'),
        ('smp', 'SMP'),
        ('sma_smk', 'SMA / SMK'),
        ('d1', 'D1'),
        ('d2', 'D2'),
        ('d3', 'D3'),
        ('d4', 'D4'),
        ('s1', 'S1'),
        ('s2', 'S2'),
        ('s3', 'S3'),
        ('lainnya', 'Lainnya'),
    ]

    name = fields.Char(
        'Nama Lengkap (Sesuai KTP)',
        required=True,
        help="Isi dengan nama lengkap sesuai KTP."
    )
    birth_place = fields.Char(
        'Tempat Lahir',
        help="Kota atau kabupaten tempat lahir sesuai KTP."
    )
    birth_date = fields.Date(
        'Tanggal Lahir',
        help="Tanggal lahir sesuai KTP."
    )
    gender = fields.Selection(
        [('male', 'Laki-laki'), ('female', 'Perempuan')],
        help="Pilih jenis kelamin."
    )
    nik_ktp = fields.Char(
        'NIK KTP',
        help="Nomor Induk Kependudukan, 16 digit sesuai KTP."
    )
    ibu_kandung = fields.Char(
        'Nama Ibu Kandung',
        help="Isi nama ibu kandung lengkap."
    )
    religion = fields.Selection(
        [
            ('islam', 'Islam'),
            ('kristen_protestan', 'Kristen Protestan'),
            ('katolik', 'Katolik'),
            ('hindu', 'Hindu'),
            ('buddha', 'Buddha'),
            ('konghucu', 'Konghucu'),
            ('kepercayaan', 'Penghayat Kepercayaan'),
            ('lainnya', 'Lainnya'),
        ],
        string='Agama',
        help="Pilih agama sesuai KTP."
    )
    email = fields.Char(
        'Email',
        help="Alamat email aktif."
    )
    marital_status = fields.Selection(
        _MARITAL_STATUS_SELECTION,
        'Status Perkawinan',
        help="Pilih status perkawinan."
    )
    join_date = fields.Date(
        'Tanggal Bergabung',
        help="Tanggal mulai bekerja."
    )
    region = fields.Char(
        'Region',
        help="Wilayah kerja atau penempatan."
    )
    npwp = fields.Char(
        'Nomor NPWP',
        help="Nomor Pokok Wajib Pajak."
    )
    bpjs_kesehatan = fields.Char(
        'Nomor BPJS Kesehatan',
        help="Nomor kartu BPJS Kesehatan."
    )
    bpjs_ketenagakerjaan = fields.Char(
        'Nomor BPJS Ketenagakerjaan',
        help="Nomor kartu BPJS Ketenagakerjaan."
    )
    posisi = fields.Selection(
        [('Freelance', 'Freelance'), 
         ('Operation', 'Operation'), 
         ('Management', 'Management')],
        help="Posisi atau level pekerjaan."
    )
    project_code_id = fields.Many2one(
        'hr.project.code',
        string='Assigned Project',
        help='Pilih proyek dari master Project Codes.'
    )
    project = fields.Char(
        string='Project',
        related='project_code_id.name',
        store=True,
        readonly=True,
        help='Nama proyek (otomatis dari master).'
    )
    phone = fields.Char(
        'Nomor Handphone',
        help="Nomor HP aktif."
    )
    address_ktp = fields.Text(
        'Alamat Tinggal Sesuai KTP',
        help="Alamat sesuai KTP."
    )
    kelurahan_ktp = fields.Char(
        'Kelurahan',
        help="Kelurahan sesuai KTP."
    )
    kecamatan_ktp = fields.Char(
        'Kecamatan',
        help="Kecamatan sesuai KTP."
    )
    kabupaten_ktp = fields.Char(
        'Kabupaten',
        help="Kabupaten sesuai KTP."
    )
    provinsi_ktp = fields.Char(
        'Provinsi',
        help="Provinsi sesuai KTP."
    )
    kode_pos = fields.Char(
        'Kode Pos',
        help="Kode pos alamat sesuai KTP."
    )

    # Emergency and bank details
    emergency_contact = fields.Char(
        'Nomor Kontak Darurat',
        help="Nomor telepon yang dapat dihubungi dalam keadaan darurat."
    )
    emergency_name = fields.Char(
        'Nama Kontak Darurat',
        help="Nama orang yang dapat dihubungi dalam keadaan darurat."
    )
    emergency_relation = fields.Selection(
        _EMERGENCY_RELATION_SELECTION,
        'Hubungan Dengan Employee',
        help="Pilih hubungan dengan kontak darurat."
    )
    bank_account = fields.Char(
        'Nomor Rekening',
        help="Nomor rekening bank untuk pembayaran gaji."
    )
    bank_name = fields.Char(
        'Nama Bank',
        help="Nama bank tempat rekening dibuat."
    )
    account_holder = fields.Char(
        'Nama Pemilik Rekening',
        help="Nama pemilik rekening bank."
    )

    # HR internal fields
    gaji_pokok = fields.Float(
        'Gaji Pokok',
        help="Jumlah gaji pokok bulanan."
    )
    department = fields.Char(
        'Department',
        help="Departemen tempat karyawan ditempatkan."
    )
    pph21 = fields.Char(
        'PPH21',
        help="Informasi terkait pajak penghasilan PPH21."
    )
    offer_letter_number = fields.Char(
        'Nomor Offering Letter',
        help="Nomor surat offering/penawaran kerja yang diterbitkan HR/Recruitment."
    )
    nomor_kontrak = fields.Char('Nomor Kontrak')

    # Additional info
    kk_number = fields.Char(
        'No Kartu Keluarga',
        help="Nomor Kartu Keluarga."
    )
    skck_number = fields.Char(
        'NO SKCK',
        help="Nomor Surat Keterangan Catatan Kepolisian."
    )
    skck_valid_date = fields.Date(
        'Masa Aktif SKCK',
        help="Tanggal kadaluarsa SKCK."
    )
    education = fields.Selection(
        _EDUCATION_SELECTION,
        'Pendidikan',
        help="Pilih pendidikan terakhir."
    )

    # Attachments
    ktp_attachment = fields.Binary('KTP', help="Scan KTP.")
    kk_attachment = fields.Binary('KK', help="Scan Kartu Keluarga.")
    photo_passport = fields.Binary('Pass Foto', help="Pas foto terbaru.")
    bank_book_attachment = fields.Binary('Foto Buku Rekening', help="Foto halaman pertama buku tabungan.")
    commitment_letter = fields.Binary('Scan Commitment Letter', help="Surat komitmen.")
    cv_file = fields.Binary('CV (Data diri)', help="Curriculum Vitae.")
    npwp_file = fields.Binary('NPWP', help="Scan NPWP.")
    skck_file = fields.Binary('SKCK', help="Scan SKCK.")
    sim_a_b1_file = fields.Binary('SIM A/B1', help="Scan SIM A atau B1.")
    sim_c_file = fields.Binary('SIM C', help="Scan SIM C.")
    health_certificate = fields.Binary('Surat Keterangan Sehat', help="Surat dari dokter yang menyatakan sehat.")
    drug_free_letter = fields.Binary('Surat Bebas Narkoba', help="Surat keterangan bebas narkoba.")
    bpjs_kesehatan_card = fields.Binary('Kartu BPJS Kesehatan / KIS', help="Scan kartu BPJS Kesehatan atau KIS.")
    bpjs_ketenagakerjaan_card = fields.Binary('Kartu BPJS Ketenagakerjaan / Jamsostek', help="Scan kartu BPJS Ketenagakerjaan atau Jamsostek.")

    recruiter_id = fields.Many2one(
        'hr.employee',
        string='Recruiter',
        help='Pilih recruiter dari daftar karyawan.'
    )
    odoo_user_id = fields.Many2one('res.users', string='Odoo User', readonly=True, copy=False)
    odoo_employee_id = fields.Many2one('hr.employee', string='Odoo Employee', readonly=True, copy=False)

    # Additional HR fields from attached image
    area = fields.Char('Area', help="Area penempatan kerja.")
    company = fields.Selection(
        [
            ('PMT Group', 'PMT Group'),
            ('HRMS Group', 'HRMS Group'),
        ],
        string='Company'
    )
    cost_center = fields.Selection(
        [
            ('SG&A', 'SG&A'),
            ('COGS', 'COGS'),
        ],
        string='Cost Center'
    )
    contract_duration = fields.Char('Contract Duration', help="Durasi kontrak kerja.")
    designation_id = fields.Many2one(
        'hr.designation',
        string='Designation',
        required=True,
        help='Pilih jabatan dari master Designation.'
    )
    position = fields.Many2one(
        'hr.job',
        string='Position',
        required=True
    )
    end_date = fields.Date('End Date', help="Tanggal akhir kontrak kerja.")
    insentif_laptop = fields.Float('Insentif/Sewa Laptop', help="Uang insentif atau sewa laptop.")
    ket_rekening = fields.Char('Ket Rekening', help="Keterangan tambahan rekening.")
    kompensasi = fields.Char('Kompensasi', help="Kompensasi yang diberikan.")
    kontrak = fields.Char('Kontrak', help="Nomor atau jenis kontrak.")
    kontrak_kerja = fields.Char('Kontrak Kerja', help="Deskripsi kontrak kerja.")
    manager_report = fields.Char('Manager/Report', help="Nama atasan langsung.")
    manager_report_id = fields.Many2one(
        'hr.employee',
        string='Manager/Report',
        help="Pilih atasan langsung dari daftar employee."
    )
    move_from_other_pt = fields.Char('New/Move dari PT lain', help="Status pindahan dari perusahaan lain.")
    nik_employee = fields.Char('NIK', readonly=True, copy=False, help="Nomor Induk Karyawan internal.")
    nomor_cl = fields.Char('Nomor CL', help="Nomor CL.")
    nomor_kontrak = fields.Char('Nomor Kontrak', help="Nomor kontrak kerja.")
    overtime_all = fields.Float('Overtime All', help="Uang lembur total.")
    periode = fields.Char('Periode', help="Periode kerja atau penggajian.")
    pic = fields.Char('PIC', help="Person in Charge.")
    replace_additional = fields.Char('Replace / Additional', help="Keterangan pengganti atau tambahan.")
    replacement = fields.Char('Replacement', help="Nama karyawan pengganti.")
    rumus_npwp2 = fields.Char('Rumus NPWP2', help="Rumus perhitungan NPWP kedua.")
    salary_replacement = fields.Float('Salary Replacement', help="Pengganti gaji.")
    shift_allowance2 = fields.Float('Shift Allowance2', help="Tunjangan shift kedua.")
    t_jabatan = fields.Float('T. Jabatan', help="Tunjangan jabatan.")
    t_lain = fields.Float('T. Lain', help="Tunjangan lain-lain.")
    t_opex_motor = fields.Float('T. OPEX & Motor', help="Tunjangan operasional & motor.")
    t_pulsa = fields.Float('T. Pulsa', help="Tunjangan pulsa.")
    t_transport = fields.Float('T. Transport', help="Tunjangan transportasi.")
    t_bpjs = fields.Float('T. BPJS', help="Tunjangan BPJS.")
    tax_status2 = fields.Char('TAX STATUS2', help="Status pajak kedua.")
    total = fields.Float('Total', help="Total kompensasi/gaji.")
    employee_type = fields.Selection(
        [('Contract', 'Contract'), ('Freelance', 'Freelance'), ('Test or Dummy', 'Test or Dummy')],
        string='Employee Type',
        help="Jenis karyawan."
    )
    employee_sub_type = fields.Selection(
        [('SG&A', 'SG&A'), ('COGS', 'COGS'), ('MR', 'MR'), ('IDP', 'IDP')],
        string='Employee Sub Type',
        help="Sub-kategori karyawan."
    )
    job_level_id = fields.Many2one(
        'hr.job.level',
        string='Job Level',
        help='Pilih job level dari master Job Levels.'
    )
    job_level_code = fields.Char(
        string='Job Level Code',
        related='job_level_id.code',
        store=True,
        readonly=True,
        help='Kode level pekerjaan (otomatis dari master).'
    )


    stage = fields.Selection(
        [
            ('draft', 'Draft'),
            ('hr_review', 'Under HR Review'),
            ('complete', 'Completed'),
            ('sent', 'Sent to Darwinbox'),
            ('error', 'Send Failed'),
            ('cancel_join', 'Cancel Join')
        ],
        default='draft',
        help="Tahap status proses recruitment."
    )
    message_last_error = fields.Text(
        "Last Error",
        help="Pesan error terakhir saat pengiriman data."
    )

    is_rehire = fields.Boolean(
        string="Rehire?",
        help="Ditandai otomatis jika kandidat terdeteksi pernah menjadi karyawan."
    )
    rehire_match_employee_id = fields.Many2one(
        'hr.employee',
        string="Matched Employee",
        help="Karyawan yang terdeteksi cocok berdasarkan NIK KTP atau email (termasuk yang non-aktif).",
        readonly=True
    )
    rehire_status = fields.Selection(
        [
            ('pending', 'Pending Review'),
            ('eligible', 'Eligible for Rehire'),
            ('not_eligible', 'Not Eligible for Rehire')
        ],
        string="Rehire Status",
        default='pending',
        help="Keputusan HR terkait kelayakan rehire kandidat."
    )
    rehire_note = fields.Text(
        string="Rehire Remark",
        help="Catatan/justifikasi HR terkait status rehire."
    )

    # (optional but useful) quick lookups
    _sql_constraints = [
        # Only add this if you truly want to enforce NIK uniqueness on applicants
        # ('uniq_nik_ktp', 'unique(nik_ktp)', 'NIK KTP sudah terdaftar pada pelamar lain!'),
    ]

    @api.onchange('nik_ktp', 'email')
    def _onchange_rehire_autoflag(self):
        """Auto-flag as rehire if we find a matching hr.employee by NIK or email (active or archived)."""
        for rec in self:
            rec.is_rehire = False
            rec.rehire_match_employee_id = False
            domain = ['|', ('active', '=', True), ('active', '=', False)]
            conds = []
            if rec.nik_ktp:
                # Often stored as identification_id on hr.employee
                conds.append(('identification_id', '=', rec.nik_ktp))
            if rec.email:
                # work_email or private_email (depending on your data usage)
                conds.append(('work_email', '=', rec.email))
                conds.append(('private_email', '=', rec.email))
            if conds:
                emp = self.env['hr.employee'].search(['&'] + domain + ['|'] * (len(conds) - 1) + conds, limit=1)
                if emp:
                    rec.is_rehire = True
                    rec.rehire_match_employee_id = emp
                    # keep status as 'pending' for HR to decide; they can then set eligible/not eligible

    @api.constrains('nik_ktp')
    def _check_nik_ktp(self):
        for rec in self:
            if rec.nik_ktp and not re.fullmatch(r'\d{16}', rec.nik_ktp):
                raise ValidationError("NIK KTP must be exactly 16 digits.")

    @api.onchange('manager_report_id')
    def _onchange_manager_report_id(self):
        for rec in self:
            rec.manager_report = rec.manager_report_id.name or False
    
    @api.model
    def create(self, vals):
        # NIK is intentionally generated later (on send-to-GD / create-employee actions),
        # not during initial recruitment form creation.
        vals = dict(vals)
        if vals.get("manager_report_id"):
            manager = self.env["hr.employee"].browse(vals["manager_report_id"])
            vals["manager_report"] = manager.name or False
        return super().create(vals)

    def write(self, vals):
        vals = dict(vals)
        if "manager_report_id" in vals:
            manager = self.env["hr.employee"].browse(vals["manager_report_id"]) if vals.get("manager_report_id") else self.env["hr.employee"]
            vals["manager_report"] = manager.name or False
        return super().write(vals)

    def _ensure_nik_employee(self):
        for rec in self:
            if rec.nik_employee:
                continue
            nik = rec.env['ir.sequence'].next_by_code('hr.recruitment.external.nik')
            if not nik:
                raise UserError("NIK sequence 'hr.recruitment.external.nik' is not configured.")
            rec.nik_employee = nik

    def _check_blacklist_nik_ktp(self):
        Employee = self.env["hr.employee"].sudo()
        Blacklist = self.env["duty.roster.blacklist"].sudo()
        for rec in self:
            if not rec.nik_ktp:
                continue
            ktp_conditions = [("identification_id", "=", rec.nik_ktp)]
            if "x_ktp_number" in Employee._fields:
                ktp_conditions = ["|", ("x_ktp_number", "=", rec.nik_ktp)] + ktp_conditions
            employee = Employee.search([("duty_roster_blacklist", "=", True)] + ktp_conditions, limit=1)
            if not employee:
                continue
            blacklisted = Blacklist.search([("employee_id", "=", employee.id)], limit=1)
            if blacklisted or employee.duty_roster_blacklist:
                raise UserError(
                    "This candidate is blacklisted for duty roster and cannot continue recruitment.\n"
                    f"Employee: {employee.name}\n"
                    f"NIK KTP: {rec.nik_ktp}"
                )

    def action_send_to_gd(self):
        """Send employee recruitment record to GreatDayHR (DEV API)."""

        Connector = self.env["hr.greatday.connector"]
        Connector._refresh_token()

        icp = self.env["ir.config_parameter"].sudo()
        token = icp.get_param("gdh.token")
        if not token:
            raise UserError("GDH Token (gdh.token) is not configured in System Parameters.")

        url = "https://dev.greatdayhr.com/api/employees/add"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        for rec in self:
            rec._check_blacklist_nik_ktp()
            rec._ensure_nik_employee()

            # 🔹 Split name — first | middle | last
            name_parts = (rec.name or "").strip().split()
            first_name = name_parts[0] if name_parts else ""
            last_name = name_parts[-1] if len(name_parts) > 1 else ""
            middle_name = " ".join(name_parts[1:-1]) if len(name_parts) > 2 else ""

            payload = [{
                "employeeNo": rec.nik_employee or "",    
                "companyId": 35290,                           # TODO: adjust mapping if PMT/HUP = different ID
                "userName": rec.email or rec.nik_employee,
                "email": rec.email or "",

                # --- Employee Name ---
                "employeeNameFirst": first_name,
                "employeeNameMiddle": middle_name,
                "employeeNameLast": last_name,

                "nationality": "Indonesia",
                # "position": rec.designation_id.name or "",
                "position": rec.position.name or "",
                "orgUnit": rec.department or "",
                "jobStatus": "PMT",

                "joinDate": rec.join_date.strftime("%Y-%m-%d") if rec.join_date else "",
                "gender": 1 if rec.gender == "male" else 2,
                "birthDay": rec.birth_date.strftime("%Y-%m-%d") if rec.birth_date else "",
                "grade": rec.job_level_id.name or "",
                "costCenter": rec.cost_center or "",

                "status": rec.employee_type,
                "workLocation": rec.area or "",
                "birthPlace": rec.birth_place or "",
                "religion": dict(self._fields['religion'].selection).get(rec.religion, ""),
                "maritalStatus": rec.marital_status or "",
                "address": rec.address_ktp or "",
                "timezoneId": 7,      # GMT+7 (Indonesia)
                "mobilePhone": rec.phone or "",
                "supervisor": rec.manager_report_id.name or rec.manager_report or "",
                "manager": rec.manager_report_id.name or rec.manager_report or "",
                "shiftPattern": rec.periode or "",
                "employmentEndDate": rec.end_date.strftime("%Y-%m-%d") if rec.end_date else "",

                # # --- Custom Fields 1–10 ---
                # "customField1": rec.posisi or "",
                # "customField2": rec.employee_sub_type or "",
                # "customField3": rec.contract_duration or "",
                # "customField4": rec.project_code_id.name or "",
                # "customField5": rec.religion or "",
                # "customField6": rec.bank_account or "",
                # "customField7": rec.bank_name or "",
                # "customField8": rec.account_holder or "",
                # "customField9": rec.ket_rekening or "",
                # "customField10": rec.replace_additional or "",

                "allowCreateNewMaster": ""
            }]

            _logger.info("📤 GD ADD Employee Payload:\n%s", json.dumps(payload, indent=2))

            response = requests.post(url, headers=headers, data=json.dumps(payload))
            _logger.info("📥 GD Response [%s]: %s", response.status_code, response.text)

            if response.status_code not in (200, 201):
                rec.stage = "error"
                rec.message_last_error = response.text
                raise UserError(f"GreatDayHR API Error:\n{response.text}")
            
            try:
                gd_result = response.json()[0]  # extract first object
            except Exception:
                rec.stage = "error"
                rec.message_last_error = response.text
                raise UserError(f"Invalid GD API response: {response.text}")

            success = gd_result.get("success")
            message = gd_result.get("message")
            emp_no = gd_result.get("empNo")

            if not success:
                # Mark failed
                rec.stage = "error"
                rec.message_last_error = message
                raise UserError(f"GreatDayHR Error for {emp_no}:\n{message}")
            
            
            # if response.status_code == 201 and response.text:

            # success
            rec.stage = "sent"

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Success",
                "message": "Employee successfully sent to GreatDayHR.",
                "sticky": False,
                "type": "success",
            },
        }
            
    def action_cancel_join(self):
        for rec in self:
            rec.stage = 'cancel_join'

    def _get_department_record(self):
        self.ensure_one()
        if not self.department:
            return False
        return self.env['hr.department'].search([('name', '=', self.department)], limit=1)

    def _prepare_odoo_user_vals(self):
        self.ensure_one()
        if not self.nik_employee:
            raise UserError("NIK is required before creating Odoo user.")
        company = self.env.company
        return {
            'name': self.name,
            'login': self.nik_employee.strip(),
            'password': 'PmT2025#',
            'email': self.email or False,
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
        }

    def _prepare_odoo_employee_vals(self, user):
        self.ensure_one()
        department = self._get_department_record()
        vals = {
            'name': self.name,
            'user_id': user.id if user else False,
            'work_email': self.email or False,
            'mobile_phone': self.phone or False,
            'job_id': self.position.id if self.position else False,
            'department_id': department.id if department else False,
            'company_id': user.company_id.id if user and user.company_id else self.env.company.id,
            'identification_id': self.nik_ktp or False,
        }
        if 'x_nik_karyawan' in self.env['hr.employee']._fields:
            vals['x_nik_karyawan'] = self.nik_employee
        if 'x_personal_email' in self.env['hr.employee']._fields:
            vals['x_personal_email'] = self.email or False
        if 'x_primary_phone' in self.env['hr.employee']._fields:
            vals['x_primary_phone'] = self.phone or False
        if 'x_project_code' in self.env['hr.employee']._fields and self.project_code_id:
            vals['x_project_code'] = self.project_code_id.code
        if 'x_project_name' in self.env['hr.employee']._fields and self.project_code_id:
            vals['x_project_name'] = self.project_code_id.name
        if 'x_designation' in self.env['hr.employee']._fields and self.designation_id:
            vals['x_designation'] = self.designation_id.name
        if 'parent_id' in self.env['hr.employee']._fields and self.manager_report_id:
            vals['parent_id'] = self.manager_report_id.id
        if 'x_date_joined' in self.env['hr.employee']._fields:
            vals['x_date_joined'] = self.join_date or False
        if 'x_contract_end_date' in self.env['hr.employee']._fields:
            vals['x_contract_end_date'] = self.end_date or False
        if 'x_position_job' in self.env['hr.employee']._fields and self.position:
            vals['x_position_job'] = self.position.id
        return vals

    def action_create_employee_odoo(self):
        Users = self.env['res.users'].sudo().with_context(no_reset_password=True)
        Employees = self.env['hr.employee'].sudo()

        for rec in self:
            rec._check_blacklist_nik_ktp()
            rec._ensure_nik_employee()

            login = rec.nik_employee.strip()
            user = rec.odoo_user_id or Users.search([('login', '=', login)], limit=1)
            if not user:
                user = Users.create(rec._prepare_odoo_user_vals())

            employee = rec.odoo_employee_id
            if not employee:
                employee_domain = []
                if 'x_nik_karyawan' in Employees._fields:
                    employee_domain = [('x_nik_karyawan', '=', login)]
                if not employee_domain and rec.nik_ktp:
                    employee_domain = [('identification_id', '=', rec.nik_ktp)]
                employee = Employees.search(employee_domain, limit=1) if employee_domain else Employees.browse()

            if employee:
                employee.write(rec._prepare_odoo_employee_vals(user))
            else:
                employee = Employees.create(rec._prepare_odoo_employee_vals(user))

            rec.write({
                'odoo_user_id': user.id,
                'odoo_employee_id': employee.id,
            })

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Success",
                "message": "Odoo user and employee created successfully.",
                "sticky": False,
                "type": "success",
            },
        }
