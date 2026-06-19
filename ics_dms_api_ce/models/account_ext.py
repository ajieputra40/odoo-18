# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class AccountAccount(models.Model):
    _inherit = "account.account"

    x_external_id = fields.Char(string="External ID (ATPM)", index=True)
    x_code = fields.Char()
    x_name = fields.Char()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            rec._sync_missing_ids_from_other_company()
            # rec._propagate_updates_to_other_companies()
        return records

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            rec._sync_missing_ids_from_other_company()
            # rec._propagate_updates_to_other_companies(vals)
        return res

    # -------------------------------
    # 🔹 1. Sync missing IDs
    # -------------------------------
    def _sync_missing_ids_from_other_company(self):
        """If current account has null/0 atpm_id or x_external_id,
        find the same account (same code, name) from another company
        and copy its atpm_id and x_external_id.
        """
        all_company_ids = self.env["res.company"].sudo().search([]).ids
        for rec in self:
            if (not rec.atpm_id or rec.atpm_id == 0) or not rec.x_external_id:
                domain = [
                    ("id", "!=", rec.id),
                    ("x_code", "=", rec.x_code),
                    ("x_name", "=", rec.x_name),
                ]
  
                other = (
                    rec.sudo()
                    .with_context(allowed_company_ids=all_company_ids, active_test=False)
                    .search(domain, limit=1)
                )
                if other:
                    updates = {}
                    if (not rec.atpm_id or rec.atpm_id == 0) and other.atpm_id:
                        updates["atpm_id"] = other.atpm_id
                    if not rec.x_external_id and other.x_external_id:
                        updates["x_external_id"] = other.x_external_id
                    if updates:
                        rec.sudo().write(updates)
                        _logger.info(f"[AUTO SYNC COA] Filled missing IDs for {rec.code}: {updates}")

    # -------------------------------
    # 🔹 2. Propagate updates globally
    # -------------------------------
    def _propagate_updates_to_other_companies(self, vals=None):
        """Whenever a COA record is updated (e.g., name, account_type, x_external_id, atpm_id),
        propagate the changes to other companies that share the same code."""
        all_company_ids = self.env["res.company"].sudo().search([]).ids
        for rec in self:
            domain = [("code", "=", rec.code), ("id", "!=", rec.id)]
            others = (
                rec.sudo()
                .with_context(allowed_company_ids=all_company_ids, active_test=False)
                .search(domain)
            )
            if others:
                update_vals = {
                    "name": rec.name,
                    "account_type": rec.account_type,
                    "atpm_id": rec.atpm_id,
                    "x_external_id": rec.x_external_id,
                }
                others.sudo().write(update_vals)
                _logger.info(f"[AUTO SYNC COA] Propagated updates for {rec.code} → {len(others)} other companies")


class AccountAccountTag(models.Model):
    _inherit = "account.account.tag"

    x_external_id = fields.Char(
        string="External ID (DMS)",
        copy=False,
        index=True
    )    

class AccountJournal(models.Model):
    _inherit = "account.journal"

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            rec._sync_missing_ids_from_other_company()
        return records

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            rec._sync_missing_ids_from_other_company()
        return res

    def _sync_missing_ids_from_other_company(self):
        """Auto-fill missing atpm_id and x_external_id for account.journal."""
        for rec in self:
            if (not rec.atpm_id or rec.atpm_id == 0) or not rec.x_external_id:
                domain = [
                    ("id", "!=", rec.id),
                    ("name", "=", rec.name),
                    ("type", "=", rec.type),
                    ("code", "=", rec.code),
                ]
                other = rec.sudo().with_context(active_test=False).search(domain, limit=1)
                if other:
                    updates = {}
                    if (not rec.atpm_id or rec.atpm_id == 0) and other.atpm_id:
                        updates["atpm_id"] = other.atpm_id
                    if not rec.x_external_id and getattr(other, "x_external_id", False):
                        updates["x_external_id"] = other.x_external_id
                    if updates:
                        rec.sudo().write(updates)
                        _logger.info(f"[AUTO SYNC] Filled missing IDs for journal '{rec.name}' → {updates}")


class AccountTax(models.Model):
    _inherit = "account.tax"

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            rec._sync_missing_ids_from_other_company()
        return records

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            rec._sync_missing_ids_from_other_company()
        return res

    def _sync_missing_ids_from_other_company(self):
        """Auto-fill missing atpm_id and x_external_id for account.tax."""
        for rec in self:
            if (not rec.atpm_id or rec.atpm_id == 0) or not rec.x_external_id:
                domain = [
                    ("id", "!=", rec.id),
                    ("name", "=", rec.name),
                    ("amount", "=", rec.amount),
                    ("type_tax_use", "=", rec.type_tax_use),
                ]
                other = rec.sudo().with_context(active_test=False).search(domain, limit=1)
                if other:
                    updates = {}
                    if (not rec.atpm_id or rec.atpm_id == 0) and other.atpm_id:
                        updates["atpm_id"] = other.atpm_id
                    if not rec.x_external_id and getattr(other, "x_external_id", False):
                        updates["x_external_id"] = other.x_external_id
                    if updates:
                        rec.sudo().write(updates)
                        _logger.info(f"[AUTO SYNC] Filled missing IDs for tax '{rec.name}' → {updates}")    
