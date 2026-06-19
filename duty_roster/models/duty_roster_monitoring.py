from odoo import models, fields, api
from datetime import date
import logging

_logger = logging.getLogger(__name__)

class DutyRosterMonitoring(models.TransientModel):
    _name = 'duty.roster.monitoring'
    _description = 'Duty Roster Monitoring Line'

    service_manager_id = fields.Many2one('hr.employee', string="Service Manager", readonly=True)
    january = fields.Date(string="January")
    february = fields.Date(string="February")
    march = fields.Date(string="March")
    april = fields.Date(string="April")
    may = fields.Date(string="May")
    june = fields.Date(string="June")
    july = fields.Date(string="July")
    august = fields.Date(string="August")
    september = fields.Date(string="September")
    october = fields.Date(string="October")
    november = fields.Date(string="November")
    december = fields.Date(string="December")
    wizard_id = fields.Many2one('duty.roster.monitoring.wizard')