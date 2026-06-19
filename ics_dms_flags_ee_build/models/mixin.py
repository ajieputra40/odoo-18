# -*- coding: utf-8 -*-
import logging
from odoo import api, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class DmsOutboundMixin(models.AbstractModel):
    _name = "dms.outbound.mixin"
    _description = "DMS Outbound Mixin"

    _dms_endpoint_upsert = ""        
    _dms_fields_watch = ()           

    def _dms_build_payload(self):
        raise NotImplementedError("_dms_build_payload must be implemented by subclass")

    def _dms_should_push_now(self, vals=None):
        if self.env.context.get("dms_skip_outbound"):
            return False
        if vals is not None and "ics_dms_integration" in vals:
            return bool(vals.get("ics_dms_integration"))
        if 'ics_dms_integration' not in self._fields:
            return False
        return any(rec.ics_dms_integration for rec in self)

    def _dms_should_push_on_write(self, vals):
        if "ics_dms_integration" in vals and vals.get("ics_dms_integration"):
            return True
        if not vals:
            return False
        watched = set(self._dms_fields_watch or ())
        if not watched:
            return self._dms_should_push_now(vals=None)
        changed_interesting = bool(watched.intersection(vals.keys()))
        return changed_interesting and self._dms_should_push_now(vals=None)

    def _dms_push_upsert(self, records):
        if not self._dms_endpoint_upsert:
            return True

        Connector = self.env["ics.dms.connector"]

        payloads = []
        for rec in records:
            try:
                payload = rec._dms_build_payload()
                if not payload:
                    _logger.info(
                        "[DMS] Skipping outbound for %s ID %s (empty payload)",
                        rec._name, rec.id
                    )
                    continue
                payloads.append(payload)
            except Exception:
                _logger.exception(
                    "[DMS] Failed to build payload for %s ID %s",
                    rec._name, rec.id
                )
                continue

        if not payloads:
            _logger.info(
                "[DMS] No valid payloads to send for model %s, skipping push",
                self._name
            )
            return True

        body = {"data": payloads}

        try:
            resp = Connector.dms_post(self._dms_endpoint_upsert, body)

            if not resp:
                raise UserError(_("DMS did not return any response"))

            if isinstance(resp, dict) and resp.get("code", 200) >= 400:
                message = (
                    resp.get("message")
                    or resp.get("error", {}).get("field", {}).get("error")
                    or _("Unknown DMS error")
                )
                raise UserError(message)

            return True

        except Exception as e:
            _logger.exception("[DMS PUSH FAILED] model=%s payload=%s", self._name, body)
            raise UserError(_("DMS Sync failed: %s") % e)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        to_push = (
            records.filtered(lambda r: r.ics_dms_integration)
            if 'ics_dms_integration' in records._fields
            else self.browse()
        )

        if to_push:
            result = self._dms_push_upsert(to_push)

            if isinstance(result, dict):
                return result

        return records

    def write(self, vals):
        res = super().write(vals)

        if 'ics_dms_integration' in self._fields and self._dms_should_push_on_write(vals):
            to_push = self.filtered(lambda r: r.ics_dms_integration)
            if to_push:
                result = self._dms_push_upsert(to_push)

                if isinstance(result, dict):
                    return result

        return res
    
    def _dms_extract_error_message(self, error):
        """
        Try to extract the most meaningful message from DMS/API error response.
        """
        if isinstance(error, dict):
            return (
                error.get("message")
                or error.get("error", {}).get("field", {}).get("error")
                or str(error)
            )
        return str(error)


    def _dms_error_popup(self, message):
        """
        Return UI popup notification action.
        """
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("DMS Synchronization Error"),
                "message": message,
                "type": "danger",
                "sticky": True,
            },
        }

