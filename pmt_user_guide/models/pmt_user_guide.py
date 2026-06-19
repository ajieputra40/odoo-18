from odoo import fields, models


class PmtUserGuideApp(models.Model):
    _name = "pmt.user.guide.app"
    _description = "PMT User Guide App"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence, name, id"

    sequence = fields.Integer(default=10, tracking=True)
    active = fields.Boolean(default=True, tracking=True)
    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, tracking=True)
    image_1920 = fields.Image(string="Guide Image")
    module_name = fields.Char(
        string="Technical Module",
        help="Technical addon name used as the source of this guide.",
        tracking=True,
    )
    summary = fields.Text(tracking=True)
    menu_root = fields.Char(
        string="Main Menu",
        help="Top-level menu users open first in Odoo.",
    )
    audience = fields.Char(
        help="High-level audience for the app, for example PMO, HR, Recruiter, IT.",
    )
    key_group_ids = fields.Many2many(
        "res.groups",
        "pmt_user_guide_app_group_rel",
        "app_id",
        "group_id",
        string="Key Access Groups",
    )
    overview_html = fields.Html(string="Overview")
    flow_ids = fields.One2many("pmt.user.guide.flow", "app_id", string="Guide Flows")
    flow_count = fields.Integer(compute="_compute_flow_count")

    def _compute_flow_count(self):
        for rec in self:
            rec.flow_count = len(rec.flow_ids)


class PmtUserGuideFlow(models.Model):
    _name = "pmt.user.guide.flow"
    _description = "PMT User Guide Flow"
    _order = "app_id, sequence, id"

    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    app_id = fields.Many2one("pmt.user.guide.app", required=True, ondelete="cascade")
    name = fields.Char(required=True)
    objective = fields.Text()
    menu_path = fields.Char(help="Functional menu path to start this step.")
    access_note = fields.Text(
        string="Who Can Access",
        help="Explain which group or role uses this flow.",
    )
    trigger_note = fields.Text(
        string="When To Use",
        help="Explain when the user should use this process step.",
    )
    detail_html = fields.Html(string="Guide Detail")
