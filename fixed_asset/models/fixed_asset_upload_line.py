from odoo import models, fields, api
from odoo.exceptions import ValidationError
import re

CATEGORY_SELECTION = [
    ('LAPTOP', 'LAPTOP'),
    ('PERSONAL COMPUTER (PC)', 'PERSONAL COMPUTER (PC)'),
    ('PORTABLE GENSET', 'PORTABLE GENSET'),
    ('CLAMP METER', 'CLAMP METER'),
    ('GROUNDING TESTER', 'GROUNDING TESTER'),
    ('SPLICER', 'SPLICER'),
    ('OTDR', 'OTDR'),
    ('OFI (OPTICAL FIBER IDENTIFIER)', 'OFI (OPTICAL FIBER IDENTIFIER)'),
    ('OPM (OPTICAL POWER METER)', 'OPM (OPTICAL POWER METER)'),
    ('STEAM AC PORTABLE', 'STEAM AC PORTABLE'),
]

BRAND_SELECTION = [(x.upper(), x.upper()) for x in [
    'ADVAN', 'AITELONG', 'AMG', 'ANRITSU', 'APPA', 'ARC', 'ASUS', 'AUTOOL', 'BADJA', 'BIRD', 'COMWAY', 'CONSTANT',
    'DEKKO', 'DELL', 'DENKO', 'DIGITAL', 'DUOYI', 'DYNATEL', 'ELEMEX/HONDA', 'EMERALD', 'FIRMAN', 'FORTUNER',
    'FUJIKURA', 'GENERAL', 'GENKO', 'GRANDWAY', 'H3I', 'HAIDAR', 'HARDDISK WD', 'HEWLLET-PACKARD', 'HIROKA',
    'HONDA', 'HONDA TENKA', 'HUAWEI', 'I-BROTHER', 'ILSINTECH', 'IMAGER', 'INNO', 'INTEL', 'INTELLITY', 'INTEX', 'IPHONE',
    'JDSU', 'JOINWIT', 'JONAR', 'KARAM', 'KIODO', 'KYORITSU', 'LENOVO', 'MAESTRO', 'MATARI', 'MATRIX', 'MAXPRO',
    'MAXTRON', 'MIZUKO', 'NANKAI', 'NIKON', 'NLG', 'OPPO', 'PETZL RIG DESCENDER', 'POTON 21', 'PRO QUIP',
    'PROC', 'PROJEC', 'PROQUIP', 'RAKITAN', 'REDMI', 'RENTELECOM', 'RHINO', 'SAMSUNG', 'SANFIX', 'SAYOTA', 'SEW',
    'SINERGY', 'SKYCOM', 'SMART KEY', 'SPICA', 'STARKE', 'SUNLITE', 'SUNRISE', 'SUUNTO', 'SWIFT', 'TASCO', 'TEMS',
    'THREVE', 'THRIVE', 'THUNDER', 'TRIBRER', 'TUMTEC', 'TYPE', 'WOLONG', 'XIAOMI', 'XIAOMI REDMI', 'YAMA', 'YAMAMOTO']]

FA_LOCATION_SELECTION = [
    ('BDG', 'REGIONAL OFFICE BANDUNG'),
    ('BDTB', 'CUSTOMER REGION - BODETABEK'),
    ('BGR', 'DROP OF POINT BOGOR'),
    ('BKS-CKR', 'CUSTOMER REGION - BECIKAR'),
    ('BTM', 'DROP OF POINT BATAM'),
    ('CKG-1', 'WAREHOUSE CIRACAS'),
    ('ID', 'CUSTOMER REGION - NATION WIDE'),
    ('ID-J', 'CUSTOMER REGION - ALL JAVA'),
    ('ID-JB', 'CUSTOMER REGION - WEST JAVA'),
    ('ID-JK', 'HEAD OFFICE JAKARTA'),
    ('ID-JK1', 'HEAD OFFICE HUP - JAKARTA'),
    ('ID-JK-BGR', 'CUSTOMER REGION - JABO'),
    ('ID-JK-BGR1', 'CUSTOMER REGION - JABO1'),
    ('ID-JK-BGR2', 'CUSTOMER REGION - JABO2'),
    ('ID-JK-BGR3', 'CUSTOMER REGION - JABO3'),
    ('ID-JT', 'CUSTOMER REGION - CENTRAL JAVA'),
    ('ID-K', 'CUSTOMER REGION - KALIMANTAN'),
    ('ID-PA', 'CUSTOMER REGION - PAPUA'),
    ('ID-RI', 'CUSTOMER REGION - CENTRAL SUMATERA'),
    ('ID-S', 'CUSTOMER REGION - SULAWESI'),
    ('ID-SS', 'CUSTOMER REGION - SOUTH SUMATERA'),
    ('ID-SU', 'CUSTOMER REGION - NORTH SUMATERA'),
    ('ID-SU-RI', 'CUSTOMER REGION - NCS'),
    ('KYB-1', 'WAREHOUSE DUREN TIGA'),
    ('MDN', 'REGIONAL OFFICE MEDAN'),
    ('MDN-1', 'WAREHOUSE MEDAN'),
    ('MKS', 'DROP OF POINT MAKASSAR'),
    ('PAD', 'DROP OF POINT PADANG'),
    ('PAL', 'DROP OF POINT PALU'),
    ('PBR', 'DROP OF POINT PEKANBARU'),
    ('PLG', 'DROP OF POINT PALEMBANG'),
    ('TNG', 'DROP OF POINT TANGERANG'),
]

KONDISI_SELECTION = [
    ('BAGUS', 'BAGUS'),
    ('RUSAK', 'RUSAK'),
    ('HILANG', 'HILANG'),
]

BRAND_SELECTION.append(('OTHERS', 'OTHERS'))

class FixedAssetUploadLine(models.Model):
    _name = 'fixed.asset.upload.line'
    _description = 'Fixed Asset Entry'

    upload_id = fields.Many2one('fixed.asset.upload', string='Upload Batch', ondelete='cascade')
    category = fields.Selection(CATEGORY_SELECTION, string='Kategori')
    brand = fields.Selection(BRAND_SELECTION, string='Merk')
    brand_custom = fields.Char(string='Merk Lainnya') 
    type = fields.Char(string='Tipe')
    model = fields.Char(string='Model')
    specification = fields.Text(string='Spesifikasi')
    serial_number = fields.Char(string='Nomor Serial', required=True)
    fa_location = fields.Selection(FA_LOCATION_SELECTION, string='Lokasi Asset/Tools')
    responsible_id = fields.Many2one('hr.employee', string='Penanggung Jawab Aset', domain="[]")
    photo_1 = fields.Binary(string='Foto Aset 1', required=True)
    photo_2 = fields.Binary(string='Foto Aset 2')
    photo_3 = fields.Binary(string='Foto Aset 3')

    nik = fields.Char(related='responsible_id.x_nik_karyawan', string='NIK', readonly=True)
    position = fields.Char(related='responsible_id.x_designation', string='Posisi', readonly=True)
    region = fields.Char(related='responsible_id.x_region_code', string='Region', readonly=True, ondelete='cascade')
    project_name = fields.Char(related='responsible_id.x_project_code', string='Project Name & Code', readonly=True)
    condition = fields.Selection(KONDISI_SELECTION, string='Kondisi')
    condition_reason = fields.Char(string='Alasan Kondisi')
    created_by = fields.Char(related='upload_id.user_id.login', string='Created By', readonly=True)
    project = fields.Char(
        string="Project Code & Name",
        compute="_compute_region_from_employee",
        store=False
    )

    @api.depends_context('uid')
    def _compute_region_from_employee(self):
        for rec in self:
            employee = self.env['hr.employee'].search([('user_id', '=', rec.upload_id.user_id.id)], limit=1)
            if employee and employee.x_project_code:
                rec.project = employee.x_project_code
            else:
                rec.project = False

    @api.onchange('type', 'model', 'specification', 'serial_number', 'brand_custom', 'condition_reason')
    def _uppercase_fields(self):
        for rec in self:
            if rec.type:
                rec.type = rec.type.upper()
            if rec.model:
                rec.model = rec.model.upper()
            if rec.specification:
                rec.specification = rec.specification.upper()
            if rec.serial_number:
                rec.serial_number = rec.serial_number.upper()
            if rec.brand_custom:
                rec.brand_custom = rec.brand_custom.upper()
            if rec.condition_reason:
                rec.condition_reason = rec.condition_reason.upper()

    @api.constrains('condition', 'condition_reason')
    def _check_condition_reason(self):
        for rec in self:
            if rec.condition in ['RUSAK', 'HILANG'] and not rec.condition_reason:
                raise ValidationError("Silakan isi 'Alasan Kondisi' untuk aset yang Rusak atau Hilang.")

    @api.onchange('brand')
    def _onchange_brand(self):
        if self.brand != 'OTHERS':
            self.brand_custom = False