# -*- coding: utf-8 -*-
from odoo import api, models, _, fields
from odoo.exceptions import UserError
from datetime import timedelta, date

class WfSuperAdminMixin(models.AbstractModel):
    _name = "wf.super.admin.mixin"
    _description = "Workflow Super Admin Mixin"

    @api.model
    def _wf_chatter_timestamp(self):
        local_dt = fields.Datetime.context_timestamp(self, fields.Datetime.now())
        return local_dt.strftime("%Y-%m-%d %H:%M:%S")

    @api.model
    def _wf_message_with_timestamp(self, message):
        return _("<b>Date Time:</b> %s<br/>%s") % (self._wf_chatter_timestamp(), message)

    def _is_super_admin(self):
        group = self.env.ref("hr_wf_super_admin.group_wf_super_admin", raise_if_not_found=False)
        return group and group in self.env.user.groups_id

    def _is_project_admin(self):
        group = self.env.ref("hr_wf_super_admin.group_admin_project", raise_if_not_found=False)
        return group and group in self.env.user.groups_id

    def _ensure_user_is(self, allowed_users):
        if self._is_super_admin():
            return True
        if self.env.user not in allowed_users:
            raise UserError(_("You are not allowed to perform this action."))

    def _ensure_user_in_group(self, group):
        if self._is_super_admin():
            return True
        if group not in self.env.user.groups_id:
            raise UserError(_("Only members of %s can perform this action.") % group.name)

    def _notify_group_super_admin(self, summary):
        """Notify target group + Super Admin"""
        super_admin_group = self.env.ref("hr_wf_super_admin.group_wf_super_admin", raise_if_not_found=False)
        user_ids = set()

        # always include super admins
        if super_admin_group:
            for user in super_admin_group.users:
                user_ids.add(user.id)

        for user_id in user_ids:
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                user_id=user_id,
                summary=summary + ' (Super Admin Notification)',
                note=_("Action required"),
                date_deadline=fields.Date.to_string(date.today()),
            )

    def _subscribe_super_admins(self):
        """Auto-subscribe super admins to chatter"""
        super_admin_group = self.env.ref("hr_wf_super_admin.group_wf_super_admin", raise_if_not_found=False)
        if super_admin_group:
            self.message_subscribe(partner_ids=super_admin_group.users.mapped("partner_id").ids)

    def _sla_activity(self, user, summary):
        self.activity_schedule(
            "mail.mail_activity_data_todo",
            user_id=user.id,
            summary=summary + ' (Super Admin Notification)',
            note=_("Action required"),
            # date_deadline=fields.Date.to_string(date.today() + timedelta(days=3)),
            date_deadline=fields.Date.to_string(date.today()),
        )
