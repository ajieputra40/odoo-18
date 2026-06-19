from odoo import models, fields, api

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    asset_line_ids = fields.One2many(
        'fixed.asset.upload.line', 
        'responsible_id', 
        string="Fixed Assets"
    )