# -*- coding: utf-8 -*-
from odoo import api, models
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _pick_default_company_id(self):
       
        active_companies = self.env.companies
        if not active_companies:
            active_companies = self.env.user.company_ids
        if active_companies:
            return min(active_companies.ids)
        return self.env.company.id

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if "company_id" in fields_list and not res.get("company_id"):
            res["company_id"] = self._pick_default_company_id()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        allowed = set(self.env.user.company_ids.ids)
        default_cid = self._pick_default_company_id()
        for vals in vals_list:
            cid = vals.get("company_id") or default_cid
            if cid not in allowed:
                raise UserError("You cannot create a contact for a company outside your Allowed Companies")
            vals["company_id"] = cid
        return super().create(vals_list)

    def write(self, vals):
        if "company_id" in vals:
            if vals["company_id"] not in self.env.user.company_ids.ids:
                raise UserError("You cannot move this contact to a company outside your Allowed Companies")
        return super().write(vals)
