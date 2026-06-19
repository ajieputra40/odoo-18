from odoo import models, fields

class AttendanceLocation(models.Model):
    _name = 'attendance.location'
    _description = 'Valid Attendance Locations'

    name = fields.Char(required=True)
    latitude = fields.Float(required=True)
    longitude = fields.Float(required=True)
    radius_meters = fields.Float(string="Radius (meters)", default=100)