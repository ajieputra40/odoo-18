from odoo import fields, models


class AventisEopexGuideApp(models.Model):
    _name = "aventis.e.opex.guide.app"
    _description = "Aventis E-OPEX Guide App"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence, name, id"

    sequence = fields.Integer(default=10, tracking=True)
    active = fields.Boolean(default=True, tracking=True)
    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, tracking=True)
    module_name = fields.Char(string="Technical Module", tracking=True)
    summary = fields.Text(tracking=True)
    menu_root = fields.Char(string="Main Menu")
    audience = fields.Char()
    overview_html = fields.Html(string="Overview")
    flow_ids = fields.One2many("aventis.e.opex.guide.flow", "app_id", string="Guide Flows")
    flow_count = fields.Integer(compute="_compute_flow_count")

    def _compute_flow_count(self):
        for rec in self:
            rec.flow_count = len(rec.flow_ids)


class AventisEopexGuideFlow(models.Model):
    _name = "aventis.e.opex.guide.flow"
    _description = "Aventis E-OPEX Guide Flow"
    _order = "app_id, sequence, id"

    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    app_id = fields.Many2one("aventis.e.opex.guide.app", required=True, ondelete="cascade")
    name = fields.Char(required=True)
    objective = fields.Text()
    menu_path = fields.Char()
    access_note = fields.Text(string="Who Can Access")
    trigger_note = fields.Text(string="When To Use")
    detail_html = fields.Html(string="Guide Detail")
