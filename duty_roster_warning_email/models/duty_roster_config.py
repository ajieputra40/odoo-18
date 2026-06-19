from odoo import models, fields, api
from datetime import date, timedelta

class DutyRosterConfig(models.Model):
    _name = 'duty.roster.config'
    _description = 'Duty Roster Email Config'

    notify_day = fields.Integer(string="Notify Day of Month", default=17)

class DutyRosterWarning(models.Model):
    _inherit = 'duty.roster.warning'

    @api.model
    def _notify_sm_warning_employees(self):
        today = date.today()
        config = self.env['duty.roster.config'].search([], limit=1)
        if not config:
            return

        notify_date = date(today.year, today.month, config.notify_day)
        if today != notify_date - timedelta(days=3):
            return

        warnings = self.search([('status', '=', 'pending_hr')])
        sm_map = {}
        for warn in warnings:
            sm_user = warn.roster_id.employee_id.user_id
            if sm_user:
                sm_map.setdefault(sm_user, []).append(warn)

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        warning_url = f"{base_url}/web#model=duty.roster.warning&view_type=list"

        for user, records in sm_map.items():
            warning_lines = ""
            for r in records:
                name = r.employee_id.name or '-'
                end = r.employee_id.x_contract_end_date or 'Unknown'
                warning_lines += f"- {name} (Contract ends: {end})\n"

            body = f'''
Dear {user.name},<br/><br/>
You have the following employee warnings:<br/>
<pre>{warning_lines}</pre>
<br/>
<a href="{warning_url}">Click here to review them</a><br/><br/>
Regards,<br/>Duty Roster Bot
'''
            user.partner_id.sudo().message_post(
                subject="Duty Roster Warning Reminder",
                body=body,
                subtype_xmlid="mail.mt_comment"
            )
