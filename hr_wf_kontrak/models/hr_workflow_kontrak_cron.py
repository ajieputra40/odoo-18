# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import date, timedelta
import logging

_logger = logging.getLogger(__name__)

class HrWorkflowKontrakCron(models.AbstractModel):
    _name = "hr.workflow.kontrak.cron"
    _description = "Automatic Kontrak Workflow Trigger Cron"

    @api.model
    def cron_trigger_contracts(self):
        """Auto-create Kontrak Workflow 37 days before employee contract ends."""
        today = date.today()
        target_date = today + timedelta(days=37)

        _logger.info(f"🔁 Checking employees with contract ending on {target_date}")

        employees = self.env["hr.employee"].search([
            ("x_contract_end_date", "=", fields.Date.to_string(target_date)),
            ("active", "=", True)
        ])

        if not employees:
            _logger.info("✅ No employees with contracts ending in 37 days.")
            return

        wf_model = self.env["hr.workflow.kontrak"]
        seq = self.env["ir.sequence"]

        for emp in employees:
            # Skip if workflow already exists for this employee
            existing = wf_model.search([
                ("employee_id", "=", emp.id),
                ("state", "in", ["draft", "l1", "l2", "hod", "ir"])
            ], limit=1)

            if existing:
                _logger.info(f"⏭️ Workflow already exists for {emp.name}, skipping.")
                continue

            # Create new workflow
            wf = wf_model.create({
                "employee_id": emp.id,
                "next_start": (emp.x_contract_end_date + timedelta(days=1)) if emp.x_contract_end_date else None,
                "next_end": (emp.x_contract_end_date + timedelta(days=365)) if emp.x_contract_end_date else None,
            })
            wf.name = seq.next_by_code("hr.workflow.kontrak") or "/"
            wf.action_submit()

            _logger.info(f"🆕 Created Kontrak WF for {emp.name} (contract ends {emp.x_contract_end_date})")

        _logger.info("✅ Kontrak Workflow auto-creation process completed.")