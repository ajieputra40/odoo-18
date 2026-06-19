# -*- coding: utf-8 -*-
import json
import logging
import hmac
import hashlib

from dateutil.relativedelta import relativedelta

import requests

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

API_ENDPOINT = "/api/warranty/new"
MAX_RETRIES = 5
RETRY_DELAYS = [1, 5, 30, 120, 360]


class WarrantySyncQueue(models.Model):
    _name = "warranty.sync.queue"
    _description = "Warranty Synchronisation Queue"
    _order = "create_date asc"

    customer_warranty_id = fields.Many2one(
        "customer.warranty",
        string="Warranty",
        required=True,
        ondelete="cascade",
    )
    payload_json = fields.Text(string="Payload", required=True)
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("done", "Done"),
            ("failed", "Failed"),
        ],
        default="pending",
        index=True,
    )
    retry_count = fields.Integer(default=0, index=True)
    last_error = fields.Text()
    next_run = fields.Datetime(index=True)
    atpm_warranty_id = fields.Char(string="ATPM Warranty ID")

    # ------------------------------------------------------------------
    # Cron entry point
    # ------------------------------------------------------------------
    @api.model
    def cron_dispatch_queue(self, limit=20):
        now = fields.Datetime.now()
        domain = [
            ("state", "in", ["pending", "failed"]),
            "|",
            ("next_run", "=", False),
            ("next_run", "<=", now),
        ]
        jobs = self.search(domain, limit=1, order="create_date asc")
        for job in jobs:
            job._process_single()
        return True

    # ------------------------------------------------------------------
    # Processing helpers
    # ------------------------------------------------------------------
    def _process_single(self):
        self.ensure_one()

        warranty = self.customer_warranty_id
        if not warranty or not warranty.exists():
            _logger.warning("Dropping orphaned warranty sync job %s", self.id)
            self.unlink()
            return

        config = self.env["ir.config_parameter"].sudo()
        base_url = (config.get_param("ics.dms.base_url.global") or "").strip()
        secret_key = config.get_param("ics.dms.api_key.outbound.global") or ""
        key_id = config.get_param("ics.dms.peer.login") or "default"

        if not base_url or not secret_key:
            self._mark_failed("Missing DMS base URL or outbound key", permanent=True)
            return

        payload_json = self.payload_json or "{}"
        endpoint = base_url.rstrip("/") + API_ENDPOINT
        timestamp = fields.Datetime.to_string(fields.Datetime.now())
        signature_message = f"{timestamp}.{payload_json}"
        signature = hmac.new(
            secret_key.encode("utf-8"),
            msg=signature_message.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        headers = {
            "Content-Type": "application/json",
            "X-DMS-Key": key_id,
            "X-DMS-Timestamp": timestamp,
            "X-DMS-Signature": signature,
        }

        try:
            response = requests.post(
                endpoint,
                data=payload_json.encode("utf-8"),
                headers=headers,
                timeout=20,
            )
        except requests.RequestException as exc:
            _logger.exception("Warranty sync HTTP error: %s", exc)
            self._mark_failed(str(exc), permanent=False)
            return

        status = response.status_code
        body_text = response.text or ""
        response_data = {}
        try:
            response_data = response.json()
        except ValueError:
            pass

        if status in (200, 201, 202):
            self._mark_done(response_data.get("atpm_warranty_id") or response_data.get("id"))
            return

        if status == 409:
            self._mark_done(response_data.get("atpm_warranty_id") or response_data.get("id"))
            return

        if status in (400, 422):
            self._mark_failed(body_text[:2000] or "Validation error", permanent=True)
            return

        if status in (401, 403):
            self._mark_failed("Authentication failed", permanent=True)
            return

        self._mark_failed(f"HTTP {status}: {body_text[:2000]}", permanent=False)

    def _mark_done(self, atpm_warranty_id=None):
        attempts = self.retry_count
        self.write({
            "state": "done",
            "retry_count": attempts,
            "last_error": False,
            "next_run": False,
            "atpm_warranty_id": atpm_warranty_id,
        })

        warranty_vals = {
            "x_sync_state": "done",
            "x_sync_attempts": attempts,
            "x_sync_last_error": False,
            "x_last_sync_at": fields.Datetime.now(),
        }
        if atpm_warranty_id:
            warranty_vals["x_sync_atpm_id"] = atpm_warranty_id
        self.customer_warranty_id.with_context(skip_warranty_sync=True).write(warranty_vals)
        _logger.info("Warranty %s synced successfully", self.customer_warranty_id.id)

    def _mark_failed(self, message, permanent=False):
        message = (message or "Unknown error")[:2000]
        retry = self.retry_count + 1
        values = {
            "state": "failed",
            "retry_count": retry,
            "last_error": message,
        }
        if permanent or retry >= MAX_RETRIES:
            values["next_run"] = False
        else:
            delay = RETRY_DELAYS[min(retry - 1, len(RETRY_DELAYS) - 1)]
            values["next_run"] = fields.Datetime.now() + relativedelta(minutes=delay)
        self.write(values)

        warranty_vals = {
            "x_sync_state": "failed",
            "x_sync_attempts": retry,
            "x_sync_last_error": message,
        }
        self.customer_warranty_id.with_context(skip_warranty_sync=True).write(warranty_vals)
        _logger.warning(
            "Warranty %s sync failed (attempt %s/%s): %s",
            self.customer_warranty_id.id,
            retry,
            MAX_RETRIES,
            message,
        )
