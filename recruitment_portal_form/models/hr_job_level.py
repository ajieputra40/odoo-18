from odoo import models, fields

class HrJobLevel(models.Model):
    _name = 'hr.job.level'
    _description = 'Job Level Master'
    _order = 'sequence, name'

    name = fields.Char('Job Level', required=True)       # e.g., "Manager"
    code = fields.Char('Job Level Code', required=True)  # e.g., "JL_04"
    grade = fields.Char('Grade')                         # e.g., "L3"
    status = fields.Selection(
        [('active', 'Active'), ('inactive', 'Inactive')],
        string='Status',
        default='active'
    )
    sequence = fields.Integer('Sequence', default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('job_level_code_uniq', 'unique(code)', 'Job Level Code must be unique.')
    ]