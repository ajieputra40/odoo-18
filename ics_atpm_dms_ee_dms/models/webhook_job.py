# -*- coding: utf-8 -*-
from odoo import api, fields, models

class ICSWebhookJob(models.Model):
    _name = "ics.webhook.job"
    _description = "Webhook job queue"
    _order = "create_date desc"
    _rec_name = "event"

    direction = fields.Selection([("in","Inbound"),("out","Outbound")], required=True, default="in")
    event = fields.Char()
    payload = fields.Text()
    status = fields.Selection([("queued","Queued"),("done","Done"),("error","Error")], default="queued")
    last_error = fields.Text()

    @api.model
    def cron_process(self, limit=50):
        jobs = self.search([("status","=","queued")], order="create_date asc", limit=limit)
        for j in jobs:
            j.status = "done"
        return True
