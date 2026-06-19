# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SopDocument(models.Model):
    _name = "sop.document"
    _description = "SOP Document"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "effective_date desc, name"

    name = fields.Char(required=True, tracking=True)
    description = fields.Html()
    department_id = fields.Many2one("hr.department", string="Department", index=True)
    sop_type_id = fields.Many2one("sop.type", string="Type", index=True)
    item_id = fields.Many2one("sop.item", string="Item", index=True)

    # File storage (kept simple; stored in filestore via attachment=True)
    file = fields.Binary(string="File", attachment=True, required=True)
    filename = fields.Char(string="Filename")
    mimetype = fields.Char(string="MIME Type")

    revision = fields.Char(string="Revision")
    effective_date = fields.Date(string="Effective Date", index=True)
    expiry_date = fields.Date(string="Expiry Date")
    is_current = fields.Boolean(default=True, tracking=True)
    is_expired = fields.Boolean(compute="_compute_is_expired", store=True)

    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("archived", "Archived"),
    ], default="draft", tracking=True, index=True)

    responsible_id = fields.Many2one("res.users", string="Owner/Responsible",
                                     default=lambda self: self.env.user)

    # Optional: limit who can read this doc via groups
    allowed_group_ids = fields.Many2many("res.groups", string="Allowed Groups")

    requires_ack = fields.Boolean(string="Requires Acknowledgement", default=False)
    ack_count = fields.Integer(compute="_compute_ack_count")

    @api.depends("expiry_date")
    def _compute_is_expired(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.is_expired = bool(rec.expiry_date and rec.expiry_date < today)

    def action_approve(self):
        for rec in self:
            if not rec.file:
                raise UserError(_("Upload the file before approving."))
            rec.write({"state": "approved"})
        return True

    def action_archive(self):
        self.write({"state": "archived", "is_current": False})
        return True

    def action_request_ack(self):
        """Create pending acknowledgements for users in selected groups."""
        for rec in self:
            if not rec.requires_ack:
                continue
            if not rec.allowed_group_ids:
                raise UserError(_("Set Allowed Groups to know who must acknowledge."))
            users = rec.allowed_group_ids.mapped("users")
            vals_list = []
            for u in users:
                exists = self.env["sop.ack"].sudo().search_count([
                    ("document_id", "=", rec.id),
                    ("user_id", "=", u.id),
                    ("state", "=", "pending"),
                ])
                if not exists:
                    vals_list.append({"document_id": rec.id, "user_id": u.id})
            if vals_list:
                self.env["sop.ack"].sudo().create(vals_list)
        return True

    def action_open_acks(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Acknowledgements"),
            "res_model": "sop.ack",
            "view_mode": "list,form",
            "domain": [("document_id", "in", self.ids)],
            "target": "current",
        }
    
    def action_preview(self):
        self.ensure_one()
        if not self.file:
            raise UserError(_("No file to preview."))
        # Buka file tanpa paksa download
        url = f"/web/content/{self._name}/{self.id}/file/{self.filename or 'file'}?download=0"
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}

    def action_download(self):
        self.ensure_one()
        if not self.file:
            raise UserError(_("No file to download."))
        # Paksa download
        url = f"/web/content/{self._name}/{self.id}/file/{self.filename or 'file'}?download=1"
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'self'}

    @api.depends()
    def _compute_ack_count(self):
        grouped = self.env["sop.ack"].read_group(
            [("document_id", "in", self.ids)],
            ["document_id"], ["document_id"]
        )
        count_map = {g["document_id"][0]: g["document_id_count"] for g in grouped}
        for rec in self:
            rec.ack_count = count_map.get(rec.id, 0)

class SopAcknowledgement(models.Model):
    _name = "sop.ack"
    _description = "SOP Acknowledgement"
    _inherit = ["mail.thread"]
    _rec_name = "user_id"

    document_id = fields.Many2one("sop.document", required=True, ondelete="cascade")
    user_id = fields.Many2one("res.users", required=True, index=True)
    state = fields.Selection([("pending", "Pending"), ("ack", "Acknowledged")],
                             default="pending", tracking=True, index=True)
    acknowledged_at = fields.Datetime()

    def action_acknowledge(self):
        self.write({"state": "ack", "acknowledged_at": fields.Datetime.now()})
        return True
    
    def action_open_document(self):
        self.ensure_one()
        doc = self.document_id
        if not doc.file:
            raise UserError(_("Document has no file."))
        url = f"/web/content/{doc._name}/{doc.id}/file/{doc.filename or 'file'}?download=0"
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}
    
class SopType(models.Model):
    _name = "sop.type"
    _description = "SOP Type"
    name = fields.Char(required=True, index=True)
    code = fields.Char()
    active = fields.Boolean(default=True)

class SopItem(models.Model):
    _name = "sop.item"
    _description = "SOP Item"
    name = fields.Char(required=True, index=True)
    code = fields.Char()
    active = fields.Boolean(default=True)

