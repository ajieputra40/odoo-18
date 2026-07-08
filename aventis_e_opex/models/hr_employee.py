from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    project_id = fields.Many2one("project.master", string="Project", tracking=True)
    project_code = fields.Char(related="project_id.project_code", string="Project Code", store=True, readonly=True)
    project_name = fields.Char(related="project_id.project_name", string="Project Name", store=True, readonly=True)
