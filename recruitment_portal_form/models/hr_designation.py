from odoo import models, fields

class HrDesignation(models.Model):
    _name = 'hr.designation'
    _description = 'Designation Master'

    name = fields.Char('Designation Name', required=True)
    code = fields.Char('Designation Code', required=True)
    department_code = fields.Char('Department Code')
    company = fields.Char('Company')