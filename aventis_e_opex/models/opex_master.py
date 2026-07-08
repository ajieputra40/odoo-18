from odoo import fields, models


class AventisOpexPm(models.Model):
    _name = "aventis.opex.pm"
    _description = "Aventis E-OPEX PM Master"
    _order = "code, name"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("aventis_opex_pm_code_uniq", "unique(code)", "PM code must be unique."),
    ]


class AventisOpexSite(models.Model):
    _name = "aventis.opex.site"
    _description = "Aventis E-OPEX Site Master"
    _order = "code, name"
    _rec_name = "code"

    code = fields.Char(string="Site ID", required=True)
    name = fields.Char(string="Site Name")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("aventis_opex_site_code_uniq", "unique(code)", "Site ID must be unique."),
    ]


class AventisOpexPoliceNumber(models.Model):
    _name = "aventis.opex.police.number"
    _description = "Aventis E-OPEX Police Number Master"
    _order = "name"

    name = fields.Char(string="Police Number", required=True)
    vehicle_id = fields.Many2one("vehicle.data", string="Vehicle Master")
    employee_id = fields.Many2one("hr.employee", string="Owner Employee", required=True)
    user_id = fields.Many2one(related="employee_id.user_id", string="Owner User", store=True, readonly=True)
    project_code = fields.Char(related="employee_id.project_id.project_code", string="Project Code", store=True, readonly=True)
    project_name = fields.Char(related="employee_id.project_id.project_name", string="Project", store=True, readonly=True)
    vehicle_last_kilometer = fields.Float(related="vehicle_id.last_kilometer", string="Last Kilometer", readonly=True)
    note = fields.Text()
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("aventis_opex_police_number_uniq", "unique(name)", "Police number must be unique."),
    ]
