from odoo import fields, models

class HREmployee(models.Model):
    _inherit = 'hr.employee'

    x_nik_karyawan = fields.Char(string='NIK Karyawan')
