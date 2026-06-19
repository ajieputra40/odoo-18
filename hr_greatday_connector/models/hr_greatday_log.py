from odoo import models, fields, api
import json

class GreatDayLog(models.Model):
    _name = "hr.greatday.log"
    _description = "Log for GreatDay API Requests"
    _order = "create_date desc"

    transaction_type = fields.Char()
    employee_id = fields.Many2one("hr.employee", string="Employee")
    status_code = fields.Char()
    status_state = fields.Selection([
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    ], default="pending", string="Status")

    payload = fields.Text(string="Payload")
    response = fields.Text(string="Response")
    duration_seconds = fields.Float(string="Duration (Seconds)", digits=(16, 2))

    workflow_model = fields.Char(string="Workflow Model")
    workflow_res_id = fields.Integer(string="Workflow Record ID")

    def action_retry(self):
        for rec in self:
            if rec.status_state != "failed":
                continue

            employee = rec.employee_id
            payload = rec.payload
            tx_type = rec.transaction_type

            cd = self.env["hr.greatday.connector"]
            try:
                cd.send_transaction(employee, tx_type, json.loads(payload)[0])
                rec.write({
                    "status_state": "success",
                    "response": "Resend success ✅",
                    "status_code": "200"
                })
            except Exception as e:
                rec.write({
                    "response": str(e),
                    "status_code": "500"
                })
