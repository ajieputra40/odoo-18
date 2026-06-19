from odoo import models, fields

class HrProjectCode(models.Model):
    _name = 'hr.project.code'
    _description = 'Project Code Master'
    _order = 'name'

    name = fields.Char('Assigned Project', required=True)              # e.g. "COGS - TIS MS XL SMART OSP SOUTH SUMATERA"
    code = fields.Char('Assigned Project Code', required=True)         # e.g. "HP 00244" / "PP 00200"
    assignment_two_group_head = fields.Char('Assignment Two Group Head')
    assignment_two_head = fields.Char('Assignment Two Head')
    assignment_two_lead = fields.Char('Assignment Two Lead')
    cost_center = fields.Char('Cost Center')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('project_code_unique', 'unique(code)', 'Assigned Project Code must be unique.'),
    ]