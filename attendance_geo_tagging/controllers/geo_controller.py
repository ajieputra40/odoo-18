from odoo import http
from odoo.http import request, route
import math

class AttendanceGeoController(http.Controller):

    @route("/attendance/geo/validate", type="json", auth="user")
    def validate_location(self, latitude, longitude):
        def haversine(lat1, lon1, lat2, lon2):
            R = 6371000
            phi1, phi2 = math.radians(lat1), math.radians(lat2)
            dphi = math.radians(lat2 - lat1)
            dlambda = math.radians(lon2 - lon1)
            a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
            return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))

        all_locations = request.env['attendance.location'].sudo().search([])
        for loc in all_locations:
            distance = haversine(latitude, longitude, loc.latitude, loc.longitude)
            if distance <= loc.radius_meters:
                return {"allow": True, "message": f"Within radius: {loc.name}"}

        return {"allow": False, "message": "You are not within a valid attendance zone."}