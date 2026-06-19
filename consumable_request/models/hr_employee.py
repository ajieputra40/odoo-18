from odoo import models, fields, api
from odoo.exceptions import UserError

class HREmployee(models.Model):
    _inherit = 'hr.employee'

    project_type = fields.Selection([
        ('project', 'Project'),
        ('non_project', 'Non-Project')
    ], string="Project Type")