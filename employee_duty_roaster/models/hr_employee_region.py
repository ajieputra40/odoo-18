from odoo import models, fields

class EmployeeRegion(models.Model):
    _name = 'employee.region'
    _description = 'Employee Region Master'

    code = fields.Char(string='Code', required=True)
    name = fields.Char(string='Name', required=True)

    def name_get(self):
        return [(rec.id, f"{rec.code} - {rec.name}") for rec in self]