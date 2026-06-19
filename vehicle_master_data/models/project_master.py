from odoo import models, fields

class ProjectMaster(models.Model):
    _name = 'project.master'
    _description = 'Project Master'
    _rec_name = 'project_code' 

    project_code = fields.Char(string='Project Code')
    project_name = fields.Char(string='Project Name')
    description = fields.Text(string='Description')