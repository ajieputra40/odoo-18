# -*- coding: utf-8 -*-
from odoo import api, fields, models

class ResUsers(models.Model):
    _inherit = "res.users"

    dms_integration_role = fields.Selection([
        ("admin", "Administrator"),
        ("user", "User"),
    ], string="DMS Integration", default="user",
       help="Define the DMS access level for this user (Administrator or User).")

    @api.onchange("dms_integration_role")
    def _onchange_dms_integration_role(self):
        """Auto-manage group membership when DMS Integration role changes."""
        admin_group = self.env.ref("ics_dms_access_control.group_dms_admin")
        user_group = self.env.ref("ics_dms_access_control.group_dms_user")

        for user in self:
            # run as superuser to avoid permission issues
            user_sudo = user.sudo()

            # remove both groups first
            user_sudo.groups_id -= (admin_group | user_group)

            # assign based on role
            if user.dms_integration_role == "admin":
                user_sudo.groups_id += admin_group
            elif user.dms_integration_role == "user":
                user_sudo.groups_id += user_group