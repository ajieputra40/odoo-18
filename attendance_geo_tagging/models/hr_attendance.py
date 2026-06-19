from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from math import radians, cos, sin, asin, sqrt

class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    check_in_latitude = fields.Float("Check-in Latitude", readonly=True)
    check_in_longitude = fields.Float("Check-in Longitude", readonly=True)
    check_out_latitude = fields.Float("Check-out Latitude", readonly=True)
    check_out_longitude = fields.Float("Check-out Longitude", readonly=True)


    def _haversine_distance_km(self, lat1, lon1, lat2, lon2):
        lat1 = round(lat1, 7)
        lon1 = round(lon1, 7)
        lat2 = round(lat2, 7)
        lon2 = round(lon2, 7)

        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        r = 6371
        return c * r

    def _haversine_distance_m(self, lat1, lon1, lat2, lon2):
        lat1 = round(lat1, 7); lon1 = round(lon1, 7)
        lat2 = round(lat2, 7); lon2 = round(lon2, 7)

        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        R_M = 6_371_000  
        return c * R_M 
    
    @api.model
    def create(self, vals):
        res = super().create(vals)
        res._validate_check_in_location(vals)
        return res

    # def write(self, vals):
    #     result = super().write(vals)
    #     self._validate_check_out_location(vals)
    #     return result
   

    def _validate_check_in_location(self, vals):
        for record in self:
            if record.employee_id.allow_remote_checkin:
                continue
            # Only validate when coords are provided in this operation
            if 'in_latitude' not in vals or 'in_longitude' not in vals:
                return  # nothing to validate in this call

            # Require actual coords (0.0 means user denied GPS)
            lat_in = float(vals.get('in_latitude') or 0.0)
            lon_in = float(vals.get('in_longitude') or 0.0)
            if not lat_in or not lon_in:
                raise ValidationError(
                    _("Location permission is required to perform check-in. "
                    "Please enable location services in your browser."))
            
            # Load configured geofences
            locations = self.env['attendance.location'].sudo().search([('radius_meters', '>', 0)])
            if not locations:
                raise ValidationError(_("No attendance locations are configured. Please contact HR."))

            nearest_loc = None
            nearest_dist = None

            for loc in locations:
                try:
                    lat = float(loc.latitude)
                    lon = float(loc.longitude)
                    radius = float(loc.radius_meters)
                except (ValueError, TypeError):
                    # Skip malformed records; don't block all check-ins
                    continue

                # Skip incomplete geofence rows
                if not lat or not lon or not radius:
                    continue

                dist_m = self._haversine_distance_m(lat, lon, lat_in, lon_in)

                # Track nearest (for informative error below)
                if nearest_dist is None or dist_m < nearest_dist:
                    nearest_dist = dist_m
                    nearest_loc = loc

                # ✅ Inside any allowed radius -> allow check-in
                if dist_m <= radius:
                    return  # success: do NOT raise

            # ❌ Outside all locations -> block with helpful message
            name = nearest_loc.name if nearest_loc else "-"
            radius_info = nearest_loc.radius_meters if nearest_loc else 0.0
            dist_info = nearest_dist if nearest_dist is not None else 0.0
            raise ValidationError(
                _("Check-in location is outside all allowed zones.\n"
                "Nearest: %(name)s — Distance: %(dist).2f m (allowed radius: %(rad).2f m)") % {
                    "name": name, "dist": dist_info, "rad": radius_info
                }
            )

            







    