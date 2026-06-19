# -*- coding: utf-8 -*-
from odoo import fields, models

class IcsDmsLog(models.Model):
    _name = "ics.dms.log"
    _description = "DMS Integration Log"
    _order = "create_date desc"

    direction = fields.Selection([("in", "Inbound"), ("out", "Outbound")], required=True)
    endpoint = fields.Char()
    status_code = fields.Integer()
    request_payload = fields.Text()
    response_payload = fields.Text()
    error = fields.Text()
