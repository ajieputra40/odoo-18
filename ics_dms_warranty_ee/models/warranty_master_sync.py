# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class WarrantyMasterSyncMixin(models.AbstractModel):
    """Reusable helpers to push warranty master data (group/component) to DMS."""

    _name = "ics.warranty.master.sync.mixin"
    _description = "Warranty master data DMS sync mixin"

    dms_sync_enabled = fields.Boolean(
        string="DMS Integration",
        help="Enable to push this record to the DMS instance whenever it changes."
    )
    dms_last_sync = fields.Datetime(string="Last DMS Sync", readonly=True)
    dms_sync_state = fields.Selection(
        [
            ("never", "Never Synced"),
            ("success", "Success"),
            ("error", "Error"),
        ],
        string="DMS Sync State",
        default="never",
        readonly=True,
    )
    dms_sync_error = fields.Text(string="Last DMS Sync Error", readonly=True)

    _dms_sync_watch_fields = tuple()

    # ------------------------------------------------------------------
    # Generic ORM hooks
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        # Only auto-sync those explicitly flagged
        to_sync = records._dms_sync_enabled_records()
        if to_sync:
            to_sync._dms_push_master()
        return records

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("dms_skip_master_sync"):
            return res

        to_sync = self._dms_sync_enabled_records()
        if not to_sync:
            return res

        if not vals:
            return res

        if self._dms_should_sync_on_write(vals):
            to_sync._dms_push_master()
        return res

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def action_sync_to_dms(self):
        flagged = self._dms_sync_enabled_records()
        if not flagged:
            raise UserError(_("Enable \"DMS Integration\" before syncing."))
        flagged._dms_push_master()
        return True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _dms_should_sync_on_write(self, vals):
        sync_flag = self._dms_sync_enabled_field()
        if sync_flag in vals:
            return bool(vals.get(sync_flag))

        watch = set(self._dms_sync_watch_fields or ())
        if not watch:
            return False

        # Many2many / One2many fields come through as command lists; treat any
        # explicit key in vals as a meaningful change.
        for key in ("line_ids", "group_ids", "product_variant_ids"):
            if key in vals and key in watch:
                return True
        return bool(watch.intersection(vals.keys()))

    def _dms_push_master(self):
        dealer_meta = self._dms_target_dealer_metadata()
        payload = self._dms_master_payload(dealer_meta)
        if not payload:
            return True

        connector = self.env["ics.dms.connector"].sudo()
        try:
            connector.dms_post("/sync/warranty/master", payload)
        except Exception as exc:  # pragma: no cover - surfaced to user
            message = str(exc)
            self.with_context(dms_skip_master_sync=True).write({
                "dms_sync_state": "error",
                "dms_sync_error": message[:2000],
            })
            raise UserError(_("Failed to push master data to DMS: %s") % message)

        self.with_context(dms_skip_master_sync=True).write({
            "dms_last_sync": fields.Datetime.now(),
            "dms_sync_state": "success",
            "dms_sync_error": False,
        })
        return True

    # Methods to be provided by concrete models ---------------------------------
    def _dms_master_payload(self, dealer_meta):
        raise NotImplementedError("_dms_master_payload must be implemented")

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------
    def _dms_sync_enabled_field(self):
        """Name of the boolean field that toggles sync for the model."""
        return "dms_sync_enabled"

    def _dms_sync_enabled_records(self):
        field_name = self._dms_sync_enabled_field()
        return self.filtered(lambda record: bool(record[field_name]))

    @api.model
    def _dms_make_external_id(self, prefix, record_id):
        return f"{prefix}:{self.env.cr.dbname}:{record_id}"

    def _dms_target_dealer_metadata(self):
        Dealer = self.env["dms.dealer.company"].sudo()
        dealers = Dealer.search([
            ("ics_flag_warranty_mgmt", "=", True),
            ("is_registered", "=", True),
        ])
        dealer_ids = []
        dealer_external_ids = []
        for dealer in dealers:
            if dealer.ics_dealer_id:
                try:
                    dealer_ids.append(int(dealer.ics_dealer_id))
                except ValueError:
                    dealer_ids.append(dealer.ics_dealer_id)
            if dealer.external_id:
                dealer_external_ids.append(dealer.external_id)
        return {
            "dealer_ids": dealer_ids,
            "dealer_external_ids": dealer_external_ids,
        }
