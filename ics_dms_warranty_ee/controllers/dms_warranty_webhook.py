# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request

class ICSDMSWarrantyWebhook(http.Controller):
    @http.route("/ics/dms/warranty/new", type="json", auth="public", methods=["POST"], csrf=False)
    def new_warranty(self, **kw):
        ICP = request.env["ir.config_parameter"].sudo()
        expected = ICP.get_param("ics_atpm_dms.webhook_secret") or ICP.get_param("ics_atpm_dms_ee.webhook_secret")
        secret = (kw or {}).get("secret") or (request.jsonrequest or {}).get("secret")
        if expected and secret != expected:
            return {"ok": False, "error": "invalid_secret"}
        payload = request.jsonrequest or kw or {}
        vals = payload.get("warranty", {})
        claims = vals.pop("claims", [])
        Warranty = request.env["dms.warranty"].sudo()
        existing = Warranty.search([("name","=", vals.get("name"))], limit=1)
        warranty = existing or Warranty.create(vals)
        if existing:
            existing.write(vals)
        for c in claims:
            c["warranty_id"] = warranty.id
        if claims:
            request.env["dms.warranty.claim"].sudo().create(claims)
        return {"ok": True, "id": warranty.id}

    @http.route("/ics/dms/warranty/update", type="json", auth="public", methods=["POST"], csrf=False)
    def update_warranty(self, **kw):
        ICP = request.env["ir.config_parameter"].sudo()
        expected = ICP.get_param("ics_atpm_dms.webhook_secret") or ICP.get_param("ics_atpm_dms_ee.webhook_secret")
        secret = (kw or {}).get("secret") or (request.jsonrequest or {}).get("secret")
        if expected and secret != expected:
            return {"ok": False, "error": "invalid_secret"}
        payload = request.jsonrequest or kw or {}
        vals = payload.get("warranty", {})
        claims = vals.pop("claims", [])
        Warranty = request.env["dms.warranty"].sudo()
        domain = []
        if vals.get("name"):
            domain.append(("name","=",vals["name"]))
        if vals.get("dms_id"):
            domain = ["|"] + domain + [("dms_id","=",vals["dms_id"])] if domain else [("dms_id","=",vals["dms_id"])]
        rec = Warranty.search(domain, limit=1) if domain else None
        if not rec:
            return {"ok": False, "error": "not_found"}
        rec.write(vals)
        if claims:
            rec.claim_ids.unlink()
            for c in claims:
                c["warranty_id"] = rec.id
            request.env["dms.warranty.claim"].sudo().create(claims)
        return {"ok": True, "id": rec.id}
