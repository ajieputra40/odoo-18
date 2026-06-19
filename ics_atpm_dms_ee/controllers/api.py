# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request, Response
import json
from odoo.exceptions import UserError

def require_api_auth(func):
    """Decorator to enforce API key authentication before endpoint is executed."""
    def wrapper(self, *args, **kwargs):
        api_key = request.httprequest.headers.get("x-api-key")
        if not api_key:
            return Response(json.dumps({
                "code": 400,
                "message": "Object key [x-api-key] is mandatory",
                "data": {},
                "error": {"field": {"x-api-key": "Object key [x-api-key] is mandatory"}}
            }), status=400, content_type="application/json")

        user_id = request.env["res.users.apikeys"]._check_credentials(scope="rpc", key=api_key)
        if not user_id:
            return Response(json.dumps({
                "code": 401,
                "message": "Unauthorized user",
                "data": {},
                "error": {"field": {"x-api-key": "Unauthorized user"}}
            }), status=401, content_type="application/json")

        request.update_env(user=user_id)
        return func(self, *args, **kwargs)
    return wrapper


class ApiController(http.Controller):

    _UPSERT_REGISTRY = {
        "product": {
            "model": "product.template",
            "search_by": ["id", "x_external_id", "default_code", "name"],
            "map": {
                "name": "name",
                "default_code": "default_code",
                "barcode": "barcode",
                "type": "type",
                "list_price": "list_price",
                "standard_price": "standard_price",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "uom_id": env["uom.uom"].sudo().search(
                    [("x_external_id", "=", params.get("uom_external_id"))], limit=1
                ).id if params.get("uom_external_id") else vals.get("uom_id"),
                "categ_id": env["product.category"].sudo().search(
                    [("x_external_id", "=", params.get("category_external_id"))], limit=1
                ).id if params.get("category_external_id") else vals.get("categ_id"),
                "company_id": env["res.company"].sudo().search(
                    [("x_external_id", "=", params.get("company_external_id"))], limit=1
                ).id if params.get("company_external_id") else vals.get("company_id"),
            }),
            "response_keys": ["name", "default_code", "type", "list_price", "standard_price"],
        },
        "partner": {
            "model": "res.partner",
            "search_by": ["id", "x_external_id", "vat", "email", "phone", "name"],
            "map": {
                "name": "name",
                "email": "email",
                "phone": "phone",
                "mobile": "mobile",
                "street": "street",
                "city": "city",
                "zip": "zip",
                "vat": "vat",
                "company_type": "company_type",
                "is_company": "is_company",
                "active": "active",
                "dms_id": "dms_id",
                "street2": "street2",
                "website": "website",
                "state_id": "state_id",
                "vat": "vat",
                "l10n_id_pkp": "l10n_id_pkp",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "partner_group_id": env["partner.group"].sudo().search(
                    [("name", "=", params.get("partner_group_name"))], limit=1
                ).id if params.get("partner_group_name") else vals.get("partner_group_name"),
                "dealer_company_id": env["dms.dealer.company"].sudo().search(
                    [("id", "=", params.get("dms_dealer_company_id"))], limit=1
                ).id if params.get("dms_dealer_company_id") else vals.get("dms_dealer_company_id"),
                "country_id": env["res.country"].sudo().search(
                    [("code", "=", params.get("country"))], limit=1
                ).id if params.get("country") else vals.get("country_id"),
                "parent_id": env["res.partner"].sudo().search(
                    [("x_external_id", "=", params.get("parent_external_id"))], limit=1
                ).id if params.get("parent_external_id") else vals.get("parent_id"),
            }),
            "response_keys": ["name", "email", "phone", "mobile", "active"],
        },

        "sale_order": {
            "model": "sale.order",
            "search_by": ["id", "x_external_id", "name"],
            "map": {
                "validity_date": "validity_date",
                "date_order": "date_order",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "dms_po": params.get("dms_po") or "",
                "dms_id": params.get("dms_id") or "",
                "x_atpm_registered": True,
                "atpm_warranty": params.get("atpm_warranty") or "",
                "partner_id": env["dms.dealer.company"].sudo().search(
                    [("ics_dealer_id", "=", params.get("partner_external_id"))], limit=1
                ).partner_id.id if params.get("partner_external_id") else None,
                "order_line": [
                    (0, 0, {
                        "product_id": env["product.product"].sudo().search(
                            [("id", "=", l.get("product_external_id").split("::")[0].split(":")[2])], limit=1
                        ).id if l.get("product_external_id") else None,
                        "name": l.get("product_name") or "",
                        "product_uom_qty": l.get("product_uom_qty") or 1.0,
                        "price_unit": l.get("price_unit") or 0.0,
                        "discount": l.get("discount") or 0.0,
                        "tax_id": [
                            (6, 0, [
                                env["account.tax"].sudo().search(
                                    [("id", "=", t.get("tax_external_id").split("::")[0].split(":")[2])], limit=1
                                ).id
                                for t in l.get("taxes", [])
                                if t.get("tax_external_id")
                            ])
                        ] if l.get("taxes") else [],
                    })
                    for l in params.get("order_line", [])
                ] if params.get("order_line") else [],
            }),
            "response_keys": ["name", "partner_id", "state"],
        },

        "delivery_order": {
            "model": "dms.order",
            "search_by": ["id", "dms_id", "dms_so"],
            "map": {
                "dms_so": "dms_so",
                "date_order": "order_date", 
                "id": "dms_id",
                "request_payload": "request_payload",
                "response_payload": "response_payload",
                "status": "status",
                "error": "error",
            },
            "extra": lambda env, params, vals: vals.update({
                "partner_id": env["res.partner"].sudo().search(
                    [("id", "=", params.get("partner_external_id"))], limit=1
                ).id if params.get("partner_external_id") else None,

                "dealer_company_id": env["dms.dealer.company"].sudo().search(
                    [("name", "=", params.get("company"))], limit=1
                ).id if params.get("company") else None,

                "order_type": params.get("order_type"),
                "sales_type": params.get("sales_type"),
                "leasing_account": env["res.partner"].sudo().search(
                    [("x_external_id", "=", params.get("leasing_account_id"))], limit=1
                ).name if params.get("leasing_account_id") else None,
                "leasing_status": params.get("leasing_status"),
                "amount_untaxed": params.get("untaxed_amount"),
                "repair_order": params.get("repair_order"),
                "amount_tax": params.get("tax_amount"),
                "amount_total": params.get("total_amount"),

                "line_ids": [
                    (0, 0, {
                        "product_id": env["product.product"].sudo().search(
                            [("id", "=", l.get("product_external_id").split("::")[0].split(":")[2])], limit=1
                        ).id if l.get("product_external_id") else None,
                        "category": l.get("category_external_id") or None,
                        "quantity": l.get("product_uom_qty") or 0.0,
                        "uom_id": env["uom.uom"].sudo().search(
                            [("id", "=", l.get("product_uom_external_id").split(":")[-1])], limit=1
                        ).id if l.get("product_uom_external_id") else None,
                        "price_unit": l.get("price_unit") or 0.0,
                        "discount": l.get("discount") or 0.0,
                        "tax_amount": l.get("amount_tax") or 0.0,
                        "amount_subtotal": l.get("amount_subtotal") or 0.0,
                        "amount_total": l.get("subtotal") or 0.0,
                        "discount": l.get("discount") or 0.0,
                        "discount_fixed": l.get("discount_fixed") or 0.0,
                        "tax_ids": [
                            (6, 0, [
                                env["account.tax"].sudo().search(
                                    [("id", "=", t.get("tax_external_id").split("::")[0].split(":")[2])], limit=1
                                ).id
                                for t in l.get("taxes", [])
                                if t.get("tax_external_id")
                            ])
                        ] if l.get("taxes") else [],
                    })
                    for l in params.get("order_line", [])
                ] if params.get("order_line") else [],

                "invoice_ids": [
                    (0, 0, {
                        "date": inv.get("date"),
                        "invoice_type": inv.get("journal_name"),
                        "journal_entry": inv.get("journal_entry"),
                        "amount": inv.get("amount"),
                        "payment_status": inv.get("payment_status"),
                    })
                    for inv in params.get("invoice_line", [])
                ] if params.get("invoice_line") else [],

               
                "lot_ids": [
                    (0, 0, {
                        "order": str(params.get("dms_so")) or "",
                        "product": str(lot.get("product") or ""),
                        "quantity": str(lot.get("quantity") or ""),
                        "uom": str(lot.get("uom") or ""),
                        "lot": str(lot.get("lot") or ""),
                        "dinamo_number": str(lot.get("dinamo_number") or ""),
                    })
                    for lot in params.get("lots", [])
                ],
                
            }),
            "response_keys": ["dms_so", "partner_id", "amount_total"],
        },
        "product_attribute": {
            "model": "product.attribute",
            "search_by": ["id", "x_external_id", "name"],
            "map": {
                "name": "name",
                "display_type": "display_type",
                "create_variant": "create_variant",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
            }),
            "response_keys": ["name", "display_type", "create_variant", "active"],
        },
    }

    def respon_messages(self, status, success, data=None, name=None, message="", error_field=None):
        return Response(json.dumps({
            "code": status,
            "message": message,
            "data": data or {},
            "error": {"field": error_field or {}}
        }), status=status, content_type="application/json")

    def _parse_data_array(self):
        payload = request.httprequest.get_json(silent=True) or {}
        raw = payload.get("data", payload)
        if isinstance(raw, dict):
            return [raw]
        if isinstance(raw, list):
            return raw
        raise UserError("Provide a JSON body with 'data' as an array or a single object")

    def _bulk_upsert(self, key, items):
        if key not in self._UPSERT_REGISTRY:
            raise UserError(f"Unknown upsert key: {key}")
        spec = self._UPSERT_REGISTRY[key]
        Model = request.env[spec["model"]].sudo()
        results = []

        for i, params in enumerate(items, start=1):
            if not isinstance(params, dict):
                raise UserError(f"Invalid item at index {i}: must be object")

            vals = {}
            for src, dst in (spec.get("map") or {}).items():
                if src in params and params.get(src) is not None:
                    vals[dst] = params.get(src)

            if callable(spec.get("extra")):
                spec["extra"](request.env, params, vals)

            rec = None
            if params.get("id"):
                rec = Model.browse(int(params["id"]))
                if not rec.exists():
                    rec = None

            if not rec:
                for f in (spec.get("search_by") or []):
                    v = params.get(f)
                    if v:
                        rec = Model.search([(f, "=", v)], limit=1)
                        if rec:
                            break

            if rec:
                rec.write(vals)
                action = "updated"
            else:
                rec = Model.create(vals)
                action = "created"

            line = {"action": action, "id": rec.id}
            for k in (spec.get("response_keys") or []):
                val = getattr(rec, k, None)
                line[k] = val.name if hasattr(val, "name") else val
            results.append(line)

        return results


    @http.route("/ics/dms/v1/partner/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    @require_api_auth
    def upsert_partner(self, **kw):
        try:
            items = self._parse_data_array()
            res = self._bulk_upsert("partner", items)
            return self.respon_messages(200, True, res, None, "Partners upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})

    @http.route("/ics/dms/v1/sale_order/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    @require_api_auth
    def upsert_sale_order(self, **kw):
        try:
            items = self._parse_data_array()
            res = self._bulk_upsert("sale_order", items)
            return self.respon_messages(200, True, res, None, "Sale Orders upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})
        

    @http.route("/ics/dms/v1/delivery_order/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    @require_api_auth
    def upsert_delivery_order(self, **kw):
        try:
            items = self._parse_data_array()

            valid_items = []
            skipped = []

            for it in items:
                invoice_lines = it.get("invoice_line") or []

                has_customer_invoice = any(
                    (inv.get("journal_name") or "").strip().lower() == "customer invoices"
                    for inv in invoice_lines
                )

                if has_customer_invoice:
                    valid_items.append(it)
                else:
                    skipped.append({
                        "external_id": it.get("external_id"),
                        "dms_so": it.get("dms_so"),
                        "reason": "Skipped because invoice journal is not 'Customer Invoices'",
                    })

            if not valid_items:
                return self.respon_messages(
                    200,
                    True,
                    {
                        "inserted": [],
                        "skipped": skipped,
                    },
                    None,
                    "All delivery orders skipped (no Customer Invoices journal found)."
                )

            res = self._bulk_upsert("delivery_order", valid_items)

            return self.respon_messages(
                200,
                True,
                {
                    "inserted": res,
                    "skipped": skipped,
                },
                None,
                "Delivery Orders upserted successfully (filtered by invoice journal)."
            )

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})
        
        

    @http.route("/ics/dms/v1/product_attribute/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    @require_api_auth
    def upsert_product_attribute(self, **kw):
        try:
            items = self._parse_data_array()
            res = self._bulk_upsert("product_attribute", items)
            return self.respon_messages(200, True, res, None, "Product Attributes upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})
        
    @http.route("/ics/dms/v1/product/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    @require_api_auth
    def upsert_product(self, **kw):
        try:
            items = self._parse_data_array()
            res = self._bulk_upsert("product", items)

            result_with_id = []
            for r in res:
                product = request.env["product.template"].sudo().browse(r["id"])
                result_with_id.append({
                    "id": product.id,
                    "name": product.name,
                    "default_code": product.default_code,
                    "list_price": product.list_price,
                })

            return self.respon_messages(200, True, result_with_id, None, "Products upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})