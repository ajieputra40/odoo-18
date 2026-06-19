from odoo import _, api, fields, models

class PurchaseRequest(models.Model):
    _inherit = "purchase.request"


    biro_jasa_request_ids = fields.One2many(comodel_name='biro.jasa.request',
        inverse_name='purchase_request_id',
        string="Biro Jasa Request")
    biro_jasa_count = fields.Integer(
        string="Biro Jasa Request Line count",
        compute="_compute_biro_jasa_count",
        readonly=True,
    )


    @api.depends("biro_jasa_request_ids")
    def _compute_biro_jasa_count(self):
        for rec in self:
            rec.biro_jasa_count = len(rec.mapped("biro_jasa_request_ids"))

    def action_view_biro_jasa_request_line(self):
        action = (
            self.env.ref("ics_biro_jasa_request.ics_biro_jasa_request_action_window")
            .sudo()
            .read()[0]
        )
        action["domain"] = [("id", "in", self.mapped("biro_jasa_request_ids").ids)]
        return action

    def button_to_approve(self):
        res = super().button_to_approve()
        self.biro_jasa_request_ids.write({'state': 'pr'})
        return res