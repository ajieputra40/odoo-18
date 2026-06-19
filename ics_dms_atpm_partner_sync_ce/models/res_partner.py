# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import json
from odoo.exceptions import UserError, ValidationError

class ResPartner(models.Model):
    _inherit = "res.partner"

    atpm_registered = fields.Boolean(
        string="ATPM Registered",
        default=False,
        help="If enabled, this contact will be created/updated in ATPM (Enterprise)."
    )
    atpm_partner_id = fields.Char(
        string="ATPM Partner ID",
        readonly=True, copy=False
    )

    _dms_endpoint_upsert = "/ics/dms/v1/partner/upsert"

    def _build_dms_payload(self):
        self.ensure_one()

        return {
            "external_id": f"contact:{self.env.cr.dbname}:{self.id}",
            "atpm_partner_id": self.atpm_partner_id,   
            "dms_id": self.id,                        
            "dms_dealer_company_id": self.env.company.atpm_id,  
            "partner_group_name": self.partner_group_id.name, 
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "mobile": self.mobile,
            "street": self.street,
            "city": self.city,
            "zip": self.zip,
            "country": self.country_id.code if self.country_id else None,
            "is_company": self.is_company,
            "active": self.active,
            "street2": self.street2,
            "website": self.website,
            "state_id": self.state_id.id,
            "vat": self.vat,
            "l10n_id_pkp": self.l10n_id_pkp,
        }

    @api.model
    def create(self, vals):
        record = super().create(vals)
        if not self.env.context.get("from_dms_api") and record.atpm_registered:
            record._push_to_dms_bulk()
        return record

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get("from_dms_api") and vals:
            if any(field in vals for field in [
                'name', 'email', 'phone', 'mobile', 'street', 'city', 'zip', 'country_id', 'atpm_registered'
            ]):
                to_push = self.filtered(lambda r: r.atpm_registered)
                if to_push:
                    to_push._push_to_dms_bulk()
        return res

    def _push_to_dms_bulk(self):
        Connector = self.env["ics.dms.connector"]
        payloads = [rec._build_dms_payload() for rec in self]
        try:
            resp = Connector.dms_post(self._dms_endpoint_upsert, {"data": payloads})
            if not resp:
                raise UserError(_("No response from DMS"))
            
            data = resp.get("data") if isinstance(resp, dict) else None
            if data:
                for rec, returned in zip(self, data):
                    atpm_id = returned.get("id")
                    if atpm_id:
                        rec.sudo().write({"atpm_id": atpm_id})

        except Exception as e:
            for rec in self:
                rec.message_post(body=f"Gagal push Contact ke DMS: {e}")