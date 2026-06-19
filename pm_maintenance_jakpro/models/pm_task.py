# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

WORK_SELECTION = [
    ("maintenance", "Maintenance"),
    ("inspection", "Inspection"),
    ("repair", "Repair"),
]

PEKERJAAN_SELECTION = [
    ("electrical", "Electrical"),
    ("civil", "Civil"),
    ("fiber_pulling", "Fiber Pulling"),
    ("other", "Other"),
]

class PMTask(models.Model):
    _name = "pm.task"
    _description = "PM Task (Jakpro)"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(default=lambda self: self.env["ir.sequence"].next_by_code("pm.task") or _("New"), readonly=True, copy=False)
    customer_id = fields.Many2one("res.partner", string="Customer", required=True)
    site_id = fields.Many2one("pm.site", string="Site", required=True)
    type_id = fields.Many2one("pm.type", string="Type")
    project_id = fields.Many2one("project.project", string="Project")
    date_work = fields.Date(string="Date")
    work_selection = fields.Selection(WORK_SELECTION, string="Works")
    pekerjaan_selection = fields.Selection(PEKERJAAN_SELECTION, string="Pekerjaan")
    no_spk = fields.Char(string="No. Surat Perintah Kerja")
    lat = fields.Float(string="Latitude")
    long = fields.Float(string="Longitude")
    contractor_id = fields.Many2one("res.partner", string="Contractor", default=lambda self: self.env.ref("pm_maintenance_jakpro.partner_hup", raise_if_not_found=False))
    operator_id = fields.Many2one("pm.operator", string="Operator")
    main_picture = fields.Image(string="Main Picture", max_width=1920, max_height=1920)

    state = fields.Selection([
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("approved", "Approved"),
        ("done", "Done")
    ], default="draft", tracking=True)

    # convenience site fields (related for reporting)
    site_name = fields.Char(related="site_id.name", store=True)
    site_code = fields.Char(related="site_id.site_code", store=True)
    site_address = fields.Char(related="site_id.address", store=True)
    site_location_name = fields.Char(related="site_id.location_name", store=True)

    image_ids = fields.One2many("pm.task.image", "task_id", string="Site Maintenance Photos")
    lampiran_group_ids = fields.One2many("pm.lampiran.group", "task_id", string="Lampiran Groups")

    def action_submit(self):
        self.write({"state": "submitted"})
        return True

    def action_approve(self):
        self.write({"state": "approved"})
        return True

    def action_done(self):
        self.write({"state": "done"})
        return True

    def action_print_site_maintenance(self):
        return self.env.ref("pm_maintenance_jakpro.action_report_pm_site_maintenance").report_action(self)

    def action_print_lampiran_telkom(self):
        return self.env.ref("pm_maintenance_jakpro.action_report_pm_lampiran_telkom").report_action(self)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            # auto bootstrap Lampiran groups for convenience
            seq = 10
            # ✅ FIX: remove the `()` call after .selection
            for key, title in self.env["pm.lampiran.group"]._fields["key"].selection:
                self.env["pm.lampiran.group"].create({
                    "task_id": rec.id,
                    "key": key,
                    "name": title,
                    "sequence": seq,
                })
                seq += 10
        return records