from odoo import api, fields, models
from odoo.exceptions import ValidationError

_OPEX_ACTIVITY_SELECTION = [
    ("pm", "PM"),
    ("cm", "CM"),
    ("survey", "Survey"),
    ("meeting", "Meeting"),
    ("training", "Training"),
    ("other", "Other"),
]


class ProjectMaster(models.Model):
    _inherit = "project.master"

    opex_activity = fields.Selection(
        _OPEX_ACTIVITY_SELECTION,
        string="E-OPEX Activity",
        default="pm",
    )
    opex_period_start = fields.Date(string="E-OPEX Period Start")
    opex_period_end = fields.Date(string="E-OPEX Period End")
    opex_period_label = fields.Char(string="E-OPEX Period", compute="_compute_opex_period_label", store=True)

    @api.depends("opex_period_start", "opex_period_end")
    def _compute_opex_period_label(self):
        for rec in self:
            if rec.opex_period_start and rec.opex_period_end:
                rec.opex_period_label = "%s - %s" % (
                    fields.Date.to_string(rec.opex_period_start),
                    fields.Date.to_string(rec.opex_period_end),
                )
            elif rec.opex_period_start:
                rec.opex_period_label = fields.Date.to_string(rec.opex_period_start)
            elif rec.opex_period_end:
                rec.opex_period_label = fields.Date.to_string(rec.opex_period_end)
            else:
                rec.opex_period_label = False

    @api.constrains("opex_period_start", "opex_period_end")
    def _check_opex_period(self):
        for rec in self:
            if rec.opex_period_start and rec.opex_period_end and rec.opex_period_end < rec.opex_period_start:
                raise ValidationError("E-OPEX period end must be greater than or equal to period start.")
