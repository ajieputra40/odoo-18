from odoo import models, fields, api

class VehicleData(models.Model):
    _name = 'vehicle.data'
    _description = 'Vehicle Master Data'
    _rec_name = 'plat_no'

    company = fields.Selection([
        ('', '---'),
        ('pmt', 'PMT'),
        ('hup', 'HUP'),
        ('idp', 'IDP'),
    ], string='Company')

    plat_no = fields.Char(string='Plat No', required=True)

    vendor_id = fields.Many2one('vendor.master', string='Vendor')

    project_id = fields.Many2one('project.master', string='Project Code')
    project_name = fields.Char(string='Project Name', related='project_id.project_name', store=True)

    employee_id = fields.Many2one(
        'hr.employee',
        string='Karyawan',
        required=True,
        domain="[('x_nik_karyawan', '!=', False)]",
        help='Assign kendaraan ke field team agar bisa dipilih di E-OPEX.',
    )
    employee_name = fields.Char(string='Name', compute='_compute_employee_name', store=True)
    last_kilometer = fields.Float(string='Last Kilometer')

    remark = fields.Text(string='Remark')

    create_date = fields.Datetime(string='Created At', readonly=True)
    write_date = fields.Datetime(string='Updated At', readonly=True)

    @api.depends('employee_id')
    def _compute_employee_name(self):
        for record in self:
            record.employee_name = record.employee_id.name if record.employee_id else False
