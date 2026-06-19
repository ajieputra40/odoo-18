from odoo import models, fields, api
from odoo.exceptions import ValidationError
import re
import logging

_logger = logging.getLogger(__name__)

CATEGORY_SELECTION = [
    ('APD', 'APD'),
    ('BASIC_TOOLS', 'Basic Tools'),
    ('VEHICLE', 'Vehicle'),
    ('IT_TOOLS', 'IT Tools'),
    ('CME_PM', 'CME-PM Tools'),
    ('TE_CM', 'TE-CM Tools'),
    ('SUPPORTING', 'Supporting Tools'),
]

ITEM_BY_CATEGORY = {
    'APD': [
        ('FIRST_AID_KIT', 'First Aid Kit'),
        ('FIRST_AID_CERT', 'First Aid Certificate'),
        ('WAH_CERT', 'WAH Certificate'),
        ('ELECTRICAL_CERT', 'Electrical Certificate'),
        ('HW_PASS_ID', 'HW PASS ID'),
        ('SAFETY_SHOES', 'Safety Shoes (SNI)'),
        ('SAFETY_GROUND_HELMET', 'Safety Ground Helmet'),
        ('SAFETY_CLIMBING_HELMET', 'Safety Climbing Helmet'),
        ('SAFETY_VEST', 'Safety Vest'),
        ('LEATHER_GLOVES', 'Leather Gloves (Climbing Gloves Rubber)'),
        ('CARABINER', 'Carabiner (Attached on Lanyard)'),
        ('WEBBING_ROPE', 'Webbing Rope (3 Meter)'),
        ('GOGGLE_SAFETY', 'Goggle Safety'),
        ('HEAD_LAMP', 'Head Lamp'),
        ('TARPAULIN', 'Tarpaulin'),
        ('SINGLE_POSITIONING_LANYARD', 'Single Positioning Lanyard'),
        ('SITE_SIGN', 'Site Sign / Banner / Barricade Line'),
        ('POLICE_LINE', 'Police Line (@50 Meter)'),
        ('FULL_BODY_HARNESS', 'Full Body Harness'),
        ('DOUBLE_SHOCK_LANYARD', 'Double Shock Absorbing Lanyard'),
    ],

    'BASIC_TOOLS': [
        ('TOOLS_BOX', 'Tools Box'),
    ],

    'VEHICLE': [
        ('MOBIL', 'Mobil'),
        ('MOTOR', 'Motor'),
        ('MOBIL', 'SIM A/C'),
        ('STNK', 'STNK'),
        ('SIM', 'SIM'),
    ],

    'IT_TOOLS': [
        ('COMPUTER', 'Computer'),
        ('HANDPHONE', 'Handphone'),
        ('PERANGKAT', 'Perangkat Computer'),
    ],

    'CME_PM': [
        ('CLAMP_METER', 'Digital Clamp Meter AC-DC'),
        ('GENSET', 'Genset'),
        ('EARTH_METER', 'Digital Earth Meter'),
        ('BATTERY_TESTER', 'Battery Tester'),
        ('GROUNDING', 'Grounding'),
        ('OTDR', 'OTDR'),
        ('OFI', 'OFI'),
    ],

    'TE_CM': [
        ('CLAMP_METER', 'Digital Clamp Meter AC-DC'),
        ('GENSET', 'Genset'),
        ('OPM', 'Optical Power Meter'),
        ('SPLICER', 'Splicer'),
        ('GROUNDING', 'Grounding'),
        ('OTDR', 'OTDR'),
        ('OFI', 'OFI'),
    ],

    'SUPPORTING': [
        ('KATROL', 'Katrol'),
        ('TAMBANG', 'Tambang 100 Meter'),
        ('CUTTING', 'Cutting Feeder'),
        ('PIPE_WRENCH', 'Pipe Wrench 10 Inch'),
    ],
}

# BRAND_SELECTION = [(x.upper(), x.upper()) for x in [
#     'ADVAN', 'AITELONG', 'AMG', 'ANRITSU', 'APPA', 'ARC', 'ASUS', 'AUTOOL', 'BADJA', 'BIRD', 'COMWAY', 'CONSTANT',
#     'DEKKO', 'DELL', 'DENKO', 'DIGITAL', 'DUOYI', 'DYNATEL', 'ELEMEX/HONDA', 'EMERALD', 'FIRMAN', 'FORTUNER',
#     'FUJIKURA', 'GENERAL', 'GENKO', 'GRANDWAY', 'H3I', 'HAIDAR', 'HARDDISK WD', 'HEWLLET-PACKARD', 'HIROKA',
#     'HONDA', 'HONDA TENKA', 'HUAWEI', 'I-BROTHER', 'ILSINTECH', 'IMAGER', 'INNO', 'INTEL', 'INTELLITY', 'INTEX', 'IPHONE',
#     'JDSU', 'JOINWIT', 'JONAR', 'KARAM', 'KIODO', 'KYORITSU', 'LENOVO', 'MAESTRO', 'MATARI', 'MATRIX', 'MAXPRO',
#     'MAXTRON', 'MIZUKO', 'NANKAI', 'NIKON', 'NLG', 'OPPO', 'PETZL RIG DESCENDER', 'POTON 21', 'PRO QUIP',
#     'PROC', 'PROJEC', 'PROQUIP', 'RAKITAN', 'REDMI', 'RENTELECOM', 'RHINO', 'SAMSUNG', 'SANFIX', 'SAYOTA', 'SEW',
#     'SINERGY', 'SKYCOM', 'SMART KEY', 'SPICA', 'STARKE', 'SUNLITE', 'SUNRISE', 'SUUNTO', 'SWIFT', 'TASCO', 'TEMS',
#     'THREVE', 'THRIVE', 'THUNDER', 'TRIBRER', 'TUMTEC', 'TYPE', 'WOLONG', 'XIAOMI', 'XIAOMI REDMI', 'YAMA', 'YAMAMOTO']]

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
    ('BELUM TERIMA', 'BELUM TERIMA'),
    ('LENGKAP', 'LENGKAP'),
    ('TIDAK LENGKAP', 'TIDAK LENGKAP'),
]

GGWP = []

# BRAND_SELECTION.append(('OTHERS', 'OTHERS'))

class AssetOpnameLine(models.Model):
    _name = 'asset.opname.line'
    _description = 'Asset Opname Entry'

    asset_opname_id = fields.Many2one(
        "asset.opname",
        string='Upload Batch',
        required=True,
        ondelete="cascade",
    )

    category_id = fields.Many2one(
        "asset.category",
        string="Kategori",
        required=True,
    )

    item_asset_id = fields.Many2one(
        "asset.item",
        string="Item / Asset",
        required=True,
        domain="[('category_id', '=', category_id), ('id', 'not in', [124, 132])]",
    )

    # brand = fields.Selection(BRAND_SELECTION, string='Merk')
    brand = fields.Char(string='Merk') 
    type = fields.Char(string='Tipe')
    model = fields.Char(string='Model')
    specification = fields.Text(string='Spesifikasi')
    serial_number = fields.Char(string='Nomor Serial')
    fa_location = fields.Selection(FA_LOCATION_SELECTION, string='Lokasi Asset/Tools')
    responsible_id = fields.Many2one('hr.employee', string='Penanggung Jawab Aset', domain="[]")
    photo_1 = fields.Binary(string='Foto Aset 1', required=True)
    photo_2 = fields.Binary(string='Foto Aset 2')
    photo_3 = fields.Binary(string='Foto Aset 3')
    photo_4 = fields.Binary(string='Foto Aset 4')
    photo_5 = fields.Binary(string='Foto Aset 5')

    nik = fields.Char(related='responsible_id.x_nik_karyawan', string='NIK', readonly=True)
    position = fields.Char(related='responsible_id.x_designation', string='Posisi', readonly=True)
    region = fields.Char(related='responsible_id.x_region_code', string='Region', readonly=True, ondelete='cascade')
    project_name = fields.Char(related='responsible_id.x_project_code', string='Project Name & Code', readonly=True)
    condition = fields.Selection(KONDISI_SELECTION, string='Kondisi')
    condition_reason = fields.Char(string='Alasan Kondisi')
    created_by = fields.Char(related='asset_opname_id.user_id.login', string='Created By', readonly=True)
    project = fields.Char(
        string="Project Code & Name",
        compute="_compute_region_from_employee",
        store=False
    )
    project_code_created_by = fields.Char(
        string="Project",
        related="asset_opname_id.user_id.employee_id.x_project_code",
        readonly=True,
        store=False,
    )

    @api.onchange('category')
    def _onchange_category(self):
        self.item_asset = False
        if self.category:
            return {
                'domain': {
                    'item_asset': ITEM_BY_CATEGORY.get(self.category, [])
                }
            }

    @api.depends_context('uid')
    def _compute_region_from_employee(self):
        for rec in self:
            employee = self.env['hr.employee'].search([('user_id', '=', rec.asset_opname_id.user_id.id)], limit=1)
            if employee and employee.x_project_code:
                rec.project = employee.x_project_code
            else:
                rec.project = False

    @api.onchange('type', 'model', 'specification', 'serial_number', 'condition_reason')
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
            if rec.condition_reason:
                rec.condition_reason = rec.condition_reason.upper()

    @api.constrains('condition', 'condition_reason')
    def _check_condition_reason(self):
        for rec in self:
            if rec.condition in ['RUSAK', 'HILANG'] and not rec.condition_reason:
                raise ValidationError("Silakan isi 'Alasan Kondisi' untuk aset yang Rusak atau Hilang.")
            


class AssetCategory(models.Model):
    _name = "asset.category"
    _description = "Asset Category"
    _order = "sequence, name"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Category code must be unique!')
    ]

class AssetItem(models.Model):
    _name = "asset.item"
    _description = "Asset Item"
    _order = "sequence, name"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    category_id = fields.Many2one(
        "asset.category",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Item code must be unique!')
    ]
