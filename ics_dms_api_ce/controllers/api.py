# -*- coding: utf-8 -*-
import json
from odoo import http, _
from odoo.http import request, Response
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

def _json(payload, status=200):
    return request.make_response(
        json.dumps(payload, ensure_ascii=False),
        headers=[("Content-Type", "application/json")],
        status=status,
    )

def _auth_ok():
    token_hdr = request.httprequest.headers.get("X-API-Key")
    expected = request.env["ir.config_parameter"].sudo().get_param(
        "ics.dms.api_key.inbound.global"
    )
    return bool(expected) and (token_hdr == expected)

def _m2m_all_companies(env):
    """Return an M2M replace command to link *all* companies."""
    all_ids = env["res.company"].sudo().search([])
    return all_ids

class IcsDmsApiController(http.Controller):

    _UPSERT_REGISTRY = {
    
        "product_category": {
            "model": "product.category",
            "search_by": ["id", "x_external_id", "name"],
            "map": {
                "name": "name",
                "property_cost_method": "property_cost_method",
                "property_valuation": "property_valuation",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "commercial_category": params.get("commercial_category") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),

                "parent_id": env["product.category"].sudo().search(
                    [("x_external_id", "=", params.get("parent_external_id"))],
                    limit=1
                ).id if params.get("parent_external_id") else vals.get("parent_id"),

                "property_account_downpayment_categ_id": env["account.account"].sudo().search(
                    [
                        ("x_external_id", "=", f"{params.get('downpayment_account_external_id')}::c{env.company.id}")
                    ],
                    limit=1
                ).id if params.get("downpayment_account_external_id") else vals.get("property_account_downpayment_categ_id"),

                "property_valuation": params.get("property_valuation") or vals.get("property_valuation"),
            }),
            "response_keys": ["name", "property_valuation"],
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
            "response_keys": ["name", "active"],
        },

        "uom_category": {
            "model": "uom.category",
            "search_by": ["id", "x_external_id", "name"],
            "map": {"name": "name", "active": "active"},
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
            }),
            "response_keys": ["name", "active"],
        },

        "uom": {
            "model": "uom.uom",
            "search_by": ["id", "x_external_id", "name"],
            "map": {
                "name": "name",
                "uom_type": "uom_type",
                "factor": "factor",
                "rounding": "rounding",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "category_id": env["uom.category"].sudo().search(
                    [("x_external_id", "=", params.get("category_external_id"))], limit=1
                ).id if params.get("category_external_id") else vals.get("category_id"),
            }),
            "response_keys": ["name", "uom_type", "active"],
        },

        "product_template": {
            "model": "product.template",
            "search_by": ["id", "x_external_id", "name"],
            "map": {
                "name": "name",
                "list_price": "list_price",
                "is_storable": "is_storable",
                "standard_price": "standard_price",
                "type": "type",
                "active": "active",
                "lot_valuated": "lot_valuated",
                "create_repair": "create_repair",
                "track_inventory": "track_inventory",
                "track_inventory_mode": "track_inventory_mode",
                "invoice_policy": "invoice_policy",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "commercial_category": params.get("commercial_category") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),

                "categ_id": env["product.category"].sudo().search(
                    [("x_external_id", "=", params.get("category_external_id"))], limit=1
                ).id if params.get("category_external_id") else vals.get("categ_id"),

                "uom_id": env["uom.uom"].sudo().search(
                    [("x_external_id", "=", params.get("uom_external_id"))], limit=1
                ).id if params.get("uom_external_id") else vals.get("uom_id"),

                "uom_po_id": env["uom.uom"].sudo().search(
                    [("x_external_id", "=", params.get("uom_po_external_id"))], limit=1
                ).id if params.get("uom_po_external_id") else vals.get("uom_po_id"),

                "tracking": params.get("track_inventory_mode"),

                "taxes_id": [
                    (6, 0, env["account.tax"].sudo().search([
                        ("x_external_id", "in", [
                            t.get("tax_external_id")
                            for t in params.get("customer_taxes", [])
                            if t.get("tax_external_id")
                        ])
                    ]).ids)
                ] if params.get("customer_taxes") else vals.get("taxes_id"),

                "supplier_taxes_id": [
                    (6, 0, env["account.tax"].sudo().search([
                        ("x_external_id", "in", [
                            t.get("tax_external_id")
                            for t in params.get("vendor_taxes", [])
                            if t.get("tax_external_id")
                        ])
                    ]).ids)
                ] if params.get("vendor_taxes") else vals.get("supplier_taxes_id"),
            }),
            "response_keys": [
                "name", "type", "active", "lot_valuated", "create_repair", "invoice_policy"
            ],
        },

        "product_pack": {
            "model": "pack.products",
            "search_by": [
                "id", 
            ],
            "map": {
                "product_id": "product_id",
                "product_tmpl_id": "product_tmpl_id",
                "price": "price",
                "quantity": "quantity",
                "qty_available": "qty_available",
                "total_available_quantity": "total_available_quantity",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
               
                "product_id": env["product.product"].sudo().search([
                    ("x_external_id", "=", params.get("product_external_id"))
                ], limit=1).id if params.get("product_external_id") else vals.get("product_id"),

                "product_tmpl_id": env["product.template"].sudo().search([
                    ("x_external_id", "=", params.get("product_template_external_id"))
                ], limit=1).id if params.get("product_template_external_id") else vals.get("product_tmpl_id"),

                "quantity": params.get("quantity", vals.get("quantity", 0)),
                "price": params.get("price", vals.get("price", 0.0)),
                "qty_available": params.get("qty_available", vals.get("qty_available", 0.0)),
                "total_available_quantity": params.get("total_available_quantity", vals.get("total_available_quantity", 0.0)),
            }),
            "response_keys": [
                "product_id",
                "product_tmpl_id",
                "quantity",
                "price",
                "qty_available",
                "total_available_quantity",
                "active",
            ],
        },

        "product": {
            "model": "product.product",
            "search_by": ["id", "x_external_id", "default_code", "barcode", "display_name", "name"],
            "map": {
                "name": "name",                
                "default_code": "default_code",
                "barcode": "barcode",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "product_tmpl_id": env["product.template"].sudo().search(
                    [("x_external_id", "=", params.get("template_external_id"))], limit=1
                ).id if params.get("template_external_id") else vals.get("product_tmpl_id"),
            }),
            "response_keys": ["default_code", "barcode", "active"],
        },

        "warranty_group": {
            "model": "warranty.group",
            "search_by": ["id", "x_external_id", "name"],
            "map": {"name": "name", "active": "active"},
            "extra": lambda env, params, vals: vals.update({
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "x_external_id": params.get("external_id") or "",
            }),
            "response_keys": ["name", "active"],
        },

        "warranty_component": {
            "model": "warranty.component",
            "search_by": ["id", "x_external_id", "name"],
            "map": {"name": "name", "active": "active"},
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "odometer_km": params.get("odometer_km"),
                "warranty_group_id": env["warranty.group"].sudo().search(
                    [("x_external_id", "=", params.get("group_external_id"))], limit=1
                ).id if params.get("group_external_id") else vals.get("warranty_group_id"),
            }),
            "response_keys": ["name", "active"],
        },

        "partner_category": {
            "model": "res.partner.category",
            "search_by": ["id", "x_external_id", "name"],
            "map": {"name": "name", "active": "active"},
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "parent_id": env["res.partner.category"].sudo().search(
                    [("x_external_id", "=", params.get("parent_external_id"))], limit=1
                ).id if params.get("parent_external_id") else False,
            }),
            "response_keys": ["name", "active"],
        },

        "partner": {
            "model": "res.partner",
            "search_by": ["id", "x_external_id", "vat", "email", "phone", "name"],
            "map": {
                "name": "name",
                "email": "email",
                "phone": "phone",
                "vat": "vat",
                "company_type": "company_type",
                "is_company": "is_company",
                "active": "active",
            },
            "extra": lambda env, params, vals: vals.update({
                "x_external_id": params.get("external_id") or "",
                "atpm_id": params.get("atpm_id") or vals.get("atpm_id"),
                "parent_id": env["res.partner"].sudo().search(
                    [("x_external_id", "=", params.get("parent_external_id"))], limit=1
                ).id if params.get("parent_external_id") else vals.get("parent_id"),
            }),
            "response_keys": ["name", "email", "phone", "active"],
        },
    }

    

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
            for field_name, value in params.items():
                if field_name in Model._fields and value not in (None, ""):
                    vals[field_name] = value

            if callable(spec.get("extra")):
                spec["extra"](request.env, params, vals)

            rec = None
            if params.get("external_id"):
                rec = Model.search([("x_external_id", "=", params["external_id"])], limit=1)
            if not rec and params.get("id"):
                rec = Model.browse(int(params["id"]))
            if not rec:
                name_field = "name" if "name" in Model._fields else None
                if name_field and params.get(name_field):
                    rec = Model.search([(name_field, "=", params[name_field])], limit=1)

            if rec:
                rec.write(vals)
                action = "updated"
            else:
                rec = Model.create(vals)
                action = "created"

            results.append({
                "action": action,
                "id": rec.id,
                "name": getattr(rec, "name", None)
            })

        return results
    
    def _sync_coa_for_new_company(self, company, coa_lines):
        """
        coa_lines is list payload same as /coa/upsert
        but we only apply to the created company (not all companies)
        """
        Account = request.env["account.account"].sudo()

        for params in coa_lines:
            code = params.get("code")
            name = params.get("name")
            external_id = params.get("external_id") or ""

            if not code or not name:
                continue

            ext_company = f"{external_id}::c{company.id}" if external_id else False

            vals = {
                "name": name,
                "code": code,
                "account_type": params.get("account_type"),
                "x_code": code,
                "x_name": name,
                "reconcile": params.get("reconcile"),
                "deprecated": params.get("deprecated"),
                "note": params.get("note") or "",
                "internal_group": params.get("internal_group"),
                "include_initial_balance": params.get("include_initial_balance"),
                "atpm_id": params.get("atpm_id"),
            }

            if ext_company and "x_external_id" in Account._fields:
                vals["x_external_id"] = ext_company

            # Odoo 17 mostly uses company_ids
            if "company_id" in Account._fields:
                vals["company_id"] = company.id
            else:
                vals["company_ids"] = [(6, 0, [company.id])]

            AccountC = Account.with_context(
                force_company=company.id,
                allowed_company_ids=[company.id],
            )

            rec = False
            if ext_company:
                rec = AccountC.search([("x_external_id", "=", ext_company)], limit=1)

            if not rec:
                rec = AccountC.search([("code", "=", code)], limit=1)

            if rec:
                rec.with_context(dms_skip_outbound=True).write(vals)
            else:
                AccountC.with_context(dms_skip_outbound=True).create(vals)


    @http.route(
        "/ics/dms/v1/ping",
        type="json",
        auth="none",
        csrf=False,
        methods=["POST"],
    )
    def ping(self, **kwargs):
        if not _auth_ok():
            return {"error": "unauthorized"}
        return {"ok": True, "pong": True}

    def _ensure_partner_groups_for_company(self, company):
        """
        Ensure default partner groups exist and are linked to the given company.
        """
        if not company:
            return

        PartnerGroup = request.env['partner.group'].sudo()
        default_groups = [
            {'name': 'VENDOR', 'type': 'purchase'},
            {'name': 'CUSTOMER', 'type': 'sales'},
            {'name': 'LEASING', 'type': 'sales_purchase'},
        ]

        for data in default_groups:
            group = PartnerGroup.search([
                ('name', '=', data['name']),
                ('type', '=', data['type']),
            ], limit=1)
            if group:
                if company not in group.company_ids:
                    group.write({'company_ids': [(4, company.id)]})
            else:
                PartnerGroup.create({
                    'name': data['name'],
                    'type': data['type'],
                    'company_ids': [(6, 0, [company.id])],
                })

    def _force_create_default_operation_types(self, warehouse):
        PickingType = request.env["stock.picking.type"].sudo()
        
        if not PickingType.search([("warehouse_id", "=", warehouse.id), ("code", "=", "incoming")], limit=1):
            PickingType.create({
                "name": f"{warehouse.name} Receipts",
                "code": "incoming",
                "warehouse_id": warehouse.id,
                "sequence_code": f"{warehouse.code}_IN",
                "default_location_dest_id": warehouse.lot_stock_id.id,
                "default_location_src_id": warehouse.wh_input_stock_loc_id.id,
                "company_id": warehouse.company_id.id,
            })


        if not PickingType.search([("warehouse_id", "=", warehouse.id), ("code", "=", "outgoing")], limit=1):
            PickingType.create({
                "name": f"{warehouse.name} Delivery Orders",
                "code": "outgoing",
                "warehouse_id": warehouse.id,
                "sequence_code": f"{warehouse.code}_OUT",
                "default_location_src_id": warehouse.lot_stock_id.id,
                "default_location_dest_id": warehouse.wh_output_stock_loc_id.id,
                "company_id": warehouse.company_id.id,
            })


        if not PickingType.search([("warehouse_id", "=", warehouse.id), ("code", "=", "internal")], limit=1):
            PickingType.create({
                "name": f"{warehouse.name} Internal Transfers",
                "code": "internal",
                "warehouse_id": warehouse.id,
                "sequence_code": f"{warehouse.code}_INT",
                "default_location_src_id": warehouse.lot_stock_id.id,
                "default_location_dest_id": warehouse.lot_stock_id.id,
                "company_id": warehouse.company_id.id,
            })

    @http.route('/ics/dms/v1/company/upsert', type='http', auth='public', methods=['POST'], csrf=False)
    def upsert_company(self, **kwargs):
        try:
            api_key = request.httprequest.headers.get('x-api-key')
            if not api_key:
                return self.respon_messages(
                    400, False, None, None,
                    "Object key [x-api-key] is mandatory",
                    {'x-api-key': 'Object key [x-api-key] is mandatory'}
                )
            if not self._auth(api_key):
                return self.respon_messages(
                    401, False, None, None,
                    "Unauthorized user",
                    {'x-api-key': 'Unauthorized user'}
                )

            payload = request.httprequest.get_json(silent=True) or {}
            raw_data = payload.get('data', payload)
            if not raw_data:
                return self.respon_messages(
                    400, False, None, None,
                    "No valid data provided",
                    {'data': "Provide a JSON body with 'data' as an array or a single object"}
                )

            if isinstance(raw_data, dict):
                company_datas = [raw_data]
            elif isinstance(raw_data, list):
                company_datas = raw_data
            else:
                return self.respon_messages(
                    400, False, None, None,
                    "Invalid data type",
                    {'data': "Expected object or list of objects"}
                )

            Company = request.env['res.company'].sudo()
            Currency = request.env['res.currency'].sudo()
            Country = request.env['res.country'].sudo()
            Partner = request.env['res.partner'].sudo()

            results = []

            def _find_company(params):
                """Match priority: id -> external_id -> code -> name."""
                cid = params.get('id')
                if cid:
                    cmp = Company.browse(int(cid))
                    if cmp.exists():
                        return cmp
                ext_id = params.get('external_id')
                if ext_id:
                    cmp = Company.search([('x_external_id', '=', ext_id)], limit=1)
                    if cmp:
                        return cmp
                code = params.get('code')
                if code:
                    cmp = Company.search([('x_company_code', '=', code)], limit=1)
                    if cmp:
                        return cmp
                name = params.get('name')
                if name:
                    cmp = Company.search([('name', '=', name)], limit=1)
                    if cmp:
                        return cmp
                return None

            for idx, params in enumerate(company_datas, start=1):
                if not isinstance(params, dict):
                    return self.respon_messages(
                        400, False, None, None,
                        f"Invalid item at index {idx}",
                        {f'data[{idx}]': 'Each item must be an object'}
                    )

                vals = {}
                map_simple = {
                    'name': 'name',
                    'external_id': 'x_external_id',
                    'code': 'x_company_code',
                }
                for src, dst in map_simple.items():
                    if params.get(src) is not None:
                        vals[dst] = params.get(src)

                if params.get("state_code"):
                    state = request.env["res.country.state"].sudo().search([
                        ("code", "=", params["state_code"])
                    ], limit=1)
                    if state:
                        vals["state_id"] = state.id
                elif params.get("state"):
                    state = request.env["res.country.state"].sudo().search([
                        ("name", "=", params["state"])
                    ], limit=1)
                    if state:
                        vals["state_id"] = state.id

                if params.get('currency'):
                    cur = Currency.search([('name', '=', params['currency'])], limit=1)
                    if not cur:
                        return self.respon_messages(
                            400, False, None, None,
                            f"Currency not found: {params['currency']}",
                            {'currency': 'Invalid currency code (e.g., USD, IDR)'}
                        )
                    vals['currency_id'] = cur.id

                if params.get('country_code'):
                    ctry = Country.search([('code', '=', params['country_code'])], limit=1)
                    if not ctry:
                        return self.respon_messages(
                            400, False, None, None,
                            f"Country not found: {params['country_code']}",
                            {'country_code': 'Invalid country 2-letter code (e.g., US, ID)'}
                        )
                    vals['country_id'] = ctry.id

                x_atpm_company_name = params.get("x_atpm_company")
                
                parentnya = request.env["res.company"].sudo().search([
                    ("name", "=", params.get("parent_name")),
                ], limit=1)

                vals["x_atpm_registered"] = params.get("x_atpm_registered") or ""
                vals["atpm_id"] = params.get("atpm_id") or 0
                vals["company_type"] = params.get("company_type")
                vals["street"] = params.get("street")
                vals["street2"] = params.get("street2")
                vals["city"] = params.get("city")
                vals["zip"] = params.get("zip")
                vals["phone"] = params.get("phone")
                vals["mobile"] = params.get("mobile")
                vals["email"] = params.get("email")
                vals["website"] = params.get("website")
                vals["company_registry"] = params.get("company_reg")
                vals["vat"] = params.get("tax_id")
                
                company = _find_company(params)

                if not company and not vals.get('name'):
                    return self.respon_messages(
                        400, False, None, None,
                        "Object key [name] is mandatory when creating a company",
                        {'name': 'Object key [name] is mandatory for create'}
                    )
                
                if company:
                    company.write(vals)
                    action = 'updated'
                    self._ensure_partner_groups_for_company(company)
                else:
                    company = Company.create(vals)
                    action = 'created'
                    self._ensure_partner_groups_for_company(company)
                    
                    try:
                        ProductTmpl = request.env['product.template'].sudo()

                        # IMPORTANT:
                        # Source company for product template copy is intentionally chosen as the
                        # company with the smallest ID (order by id ASC).
                        #
                        # Reason:
                        # - This code runs in a public API context (receiver side), not user-driven.
                        # - Using the logged-in user's company is unsafe and non-deterministic.
                        # - Hardcoding an ID (e.g. browse(1)) is fragile across environments.
                        # - Lowest-ID company provides a deterministic and environment-independent source.
                        #
                        # Note:
                        # If business rules change, this can be replaced by:
                        # - an explicit payload parameter, or
                        # - a system parameter (ir.config_parameter).

                        source_company = request.env['res.company'].sudo().search(
                            [],
                            order="id asc",
                            limit=1
                        )

                        if not source_company.exists():
                            _logger.warning("[UPSERT COMPANY] ⚠️ Source company not found, skipping product copy")
                        else:
                            templates = ProductTmpl.with_company(source_company).search([
                                '|',
                                ('company_id', '=', False),
                                ('company_id', '=', source_company.id),
                            ])

                            for tmpl in templates:
                                existing = ProductTmpl.with_company(company).search([
                                    ('name', '=', tmpl.name),
                                    ('default_code', '=', tmpl.default_code),
                                    '|',
                                    ('company_id', '=', False),
                                    ('company_id', '=', company.id),
                                ], limit=1)

                                if existing:
                                    continue

                                cost = tmpl.with_company(source_company).standard_price

                                new_vals = tmpl.copy_data()[0]
                                new_vals['name'] = tmpl.name
                                new_vals['company_id'] = company.id
                                new_vals.pop('id', None)

                                new_tmpl = ProductTmpl.with_company(company).create(new_vals)

                                new_tmpl.with_company(company).write({
                                    "standard_price": cost
                                })

                                try:
                                    old_variant = tmpl.product_variant_id
                                    new_variant = new_tmpl.product_variant_id

                                    if old_variant and new_variant:
                                        old_ext = getattr(old_variant, "x_external_id", False)
                                        old_atpm = getattr(old_variant, "atpm_id", False)

                                        new_ext = old_ext
                                        if old_ext and "::c" not in old_ext:
                                            new_ext = f"{old_ext}::c{company.id}"

                                        write_vals = {}
                                        if "atpm_id" in new_variant._fields:
                                            write_vals["atpm_id"] = old_atpm

                                        if "x_external_id" in new_variant._fields:
                                            write_vals["x_external_id"] = new_ext or False

                                        if "barcode" in new_variant._fields:
                                            write_vals["barcode"] = old_variant.barcode

                                        if "default_code" in new_variant._fields:
                                            write_vals["default_code"] = old_variant.default_code

                                        if write_vals:
                                            new_variant.with_company(company).write(write_vals)

                                except Exception as e:
                                    _logger.warning(f"[UPSERT COMPANY] ⚠️ Failed to copy product.variant fields: {e}")

                    except Exception as e:
                        _logger.warning(f"[UPSERT COMPANY] ⚠️ Failed to copy products: {e}")

                    companies = request.env["res.company"].sudo().search([])

                    partner_company_specific = None

                    partner_external_id_atpm = params.get("partner_external_id")

                    for comp in companies:
                        partner = request.env["res.partner"].with_company(comp).sudo().search([
                            ("name", "=", company.name),
                            ("company_id", "=", comp.id)
                        ], limit=1)

                        statenya = request.env["res.country.state"].sudo().search([
                            ("code", "=", params.get("state_code")),
                            ("name", "=", params.get("state")),
                        ], limit=1)

                        partner_external_id = f"{partner_external_id_atpm}::c{comp.id}" if partner_external_id_atpm else False

                        if not partner:
                            partner_vals = {
                                "name": company.name,
                                "company_type": "company",
                                "is_company": True,
                                "x_external_id": partner_external_id,
                                "atpm_id": params.get("partner_id"),
                                "company_id": comp.id,
                                "street" : params.get("street"),
                                "street2" : params.get("street2"),
                                "city" : params.get("city"),
                                "zip" : params.get("zip"),
                                "phone" : params.get("phone"),
                                "vat" : params.get("tax_id"),
                                "company_registry" : params.get("company_reg"),
                                "state_id" : statenya.id,
                                "mobile" : params.get("mobile"),
                                "email" : params.get("email"),
                                "website" : params.get("website"),
                                "parent_id" : parentnya.id,
                            }
                            partner = request.env["res.partner"].with_company(comp).sudo().create(partner_vals)

                        else:
                            partner.write({
                                "x_external_id": partner_external_id,
                                "atpm_id": params.get("partner_id"),
                            })


                        if comp.id == company.id:
                            partner_company_specific = partner


                    if partner_company_specific:
                        company.partner_id = partner_company_specific.id

                    try:
                        WarehouseModel = request.env["stock.warehouse"].with_company(company).sudo()

                        existing_wh = WarehouseModel.search([("company_id", "=", company.id)], limit=1)

                        partnernya = request.env["res.partner"].with_company(company).sudo().search([
                            ("name", "=", company.name),
                            ("company_id", "=", company.id)
                        ], limit=1)

                        if not existing_wh:
                            wh_code = (company.x_company_code or company.name[:3]).upper()[:5]
                            wh_vals = {
                                "name": f"{company.name} Main Warehouse",
                                "code": wh_code,
                                "company_id": company.id,
                                "partner_id": partnernya.id,
                            }

                            WarehouseModel.sudo().create(wh_vals)


                    except Exception as e:
                        _logger.warning(f"⚠️ Failed to create warehouse or picking types: {e}")

                    partner_external_id_bottom = f"{partner_external_id_atpm}::c{company.id}" if partner_external_id_atpm else False

                    if not company.partner_id:
                        partner_vals = {
                            "name": company.name,
                            "company_type": "company",
                            "is_company": True,
                            "x_external_id": partner_external_id_bottom,
                            "atpm_id": params.get("partner_id"),
                        }
                        partner = request.env["res.partner"].sudo().create(partner_vals)
                        company.partner_id = partner.id
                    else:
                        company.partner_id.write({
                            "name": company.name,
                            "x_external_id": partner_external_id_bottom,
                            "atpm_id": params.get("partner_id"),
                        })


                    if x_atpm_company_name:
                        partner = Partner.with_company(company).sudo().search([
                            ("name", "=", x_atpm_company_name),
                            ("company_id", "=", company.id)
                        ], limit=1)

                        if not partner:
                            partner_vals = {
                                "name": x_atpm_company_name,
                                "company_type": "company",
                                "is_company": True,
                                "company_id": company.id,
                            }
                            new_partner = Partner.with_company(company).sudo().create(partner_vals)

                            company.write({
                                "x_atpm_company": new_partner.id,
                            })


                results.append({
                    'action': action,
                    'id': company.id,
                    'name': company.name,
                    'code': company.x_company_code or '',
                    'external_id': company.x_external_id or '',
                    'currency': company.currency_id and company.currency_id.name or '',
                    'country_code': company.country_id and company.country_id.code or '',
                })

            return self.respon_messages(
                200, True, results, None,
                "Companies upserted successfully"
            )

        except UserError as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, False, False, str(e), {'error': str(e)})

    @http.route('/ics/dms/v1/company/get', type='http', auth='public', methods=['GET'], csrf=False)
    def get_company(self, **kwargs):
        try:
            api_key = request.httprequest.headers.get('x-api-key')
            if not api_key:
                return self.respon_messages(
                    400, False, None, None,
                    "Object key [x-api-key] is mandatory",
                    {'x-api-key': 'Object key [x-api-key] is mandatory'}
                )
            if not self._auth(api_key):
                return self.respon_messages(
                    401, False, None, None,
                    "Unauthorized user",
                    {'x-api-key': 'Unauthorized user'}
                )

            q_id          = request.httprequest.args.get('id')
            q_external_id = request.httprequest.args.get('external_id')
            q_code        = request.httprequest.args.get('code')
            q_name        = request.httprequest.args.get('name')

            if not any([q_id, q_external_id, q_code, q_name]):
                return self.respon_messages(
                    400, False, None, None,
                    "At least one identifier is required: id, external_id, code, or name",
                    {'params': 'Provide ?id=, ?external_id=, ?code=, or ?name='}
                )

            Company = request.env['res.company'].sudo()

            company = None
            if q_id:
                try:
                    company = Company.browse(int(q_id))
                    if not company.exists():
                        company = None
                except ValueError:
                    return self.respon_messages(
                        400, False, None, None,
                        "Invalid id (must be integer)",
                        {'id': 'Invalid integer'}
                    )

            if not company and q_external_id:
                company = Company.search([('x_external_id', '=', q_external_id)], limit=1)
            if not company and q_code:
                company = Company.search([('x_company_code', '=', q_code)], limit=1)
            if not company and q_name:
                company = Company.search([('name', '=', q_name)], limit=1)

            if not company:
                return self.respon_messages(
                    200, False, None, None,
                    "Company not found",
                    {
                        'id': q_id or '',
                        'external_id': q_external_id or '',
                        'code': q_code or '',
                        'name': q_name or ''
                    }
                )

            payload = {
                'id': company.id,
                'name': company.name,
                'code': company.x_company_code or '',
                'external_id': company.x_external_id or '',
                'currency': company.currency_id.name if company.currency_id else None,
                'country_code': company.country_id.code if company.country_id else None,
                'active': bool(company.active),
            }

            return self.respon_messages(200, True, payload, None, "Company retrieved successfully")

        except UserError as e:
            return self.respon_messages(400, False, None, None, str(e), {'error': str(e)})

        except Exception as e:
            return self.respon_messages(500, False, None, None, str(e), {'error': str(e)})

    @http.route('/ics/dms/v1/company/list', type='http', auth='none', methods=['GET'], csrf=False)
    def list_company(self, **kwargs):
        try:
            api_key = request.httprequest.headers.get('x-api-key')
            if not api_key:
                return self.respon_messages(
                    400, False, None, None,
                    "Object key [x-api-key] is mandatory",
                    {'x-api-key': 'Object key [x-api-key] is mandatory'}
                )
            if not self._auth(api_key):
                return self.respon_messages(
                    401, False, None, None,
                    "Unauthorized user",
                    {'x-api-key': 'Unauthorized user'}
                )

            args = request.httprequest.args
            active_raw = args.get('active')     
            q         = args.get('q')     
            limit     = args.get('limit')
            offset    = args.get('offset')
            order     = args.get('order') or 'id asc'   

            try:
                limit = int(limit) if limit is not None else 80
                limit = max(1, min(limit, 200))  
            except ValueError:
                return self.respon_messages(
                    400, False, None, None,
                    "Invalid limit (must be integer)",
                    {'limit': 'Invalid integer'}
                )
            try:
                offset = int(offset) if offset is not None else 0
                offset = max(0, offset)
            except ValueError:
                return self.respon_messages(
                    400, False, None, None,
                    "Invalid offset (must be integer)",
                    {'offset': 'Invalid integer'}
                )

            dom = []
            if active_raw is not None:
                active_bool = active_raw in ('1', 'true', 'True', 't', 'yes', 'y')
                dom.append(('active', '=', active_bool))

            Company = request.env['res.company'].sudo()

            if q:
                dom = ['|', '|', ('name', 'ilike', q),
                              ('x_company_code', 'ilike', q),
                              ('x_external_id', 'ilike', q)] + dom

            total = Company.search_count(dom)

            recs = Company.search(dom, order=order, limit=limit, offset=offset)

            data = [{
                'id': c.id,
                'name': c.name or '',
                'code': c.x_company_code or '',
                'external_id': c.x_external_id or '',
                'currency': c.currency_id.name if c.currency_id else None,
                'country_code': c.country_id.code if c.country_id else None,
                'active': bool(c.active),
            } for c in recs]

            meta = {
                'total': total,
                'limit': limit,
                'offset': offset,
                'returned': len(data),
                'order': order,
                'filters': {
                    'active': active_raw if active_raw is not None else None,
                    'q': q or None,
                }
            }

            return self.respon_messages(200, True, {'items': data, 'meta': meta}, None, "Companies listed successfully")

        except UserError as e:
            return self.respon_messages(400, False, None, None, str(e), {'error': str(e)})

        except Exception as e:
            return self.respon_messages(500, False, None, None, str(e), {'error': str(e)})


    def _auth_header_or_401(self):
        api_key = request.httprequest.headers.get("x-api-key")
        if not api_key:
            return self.respon_messages(400, False, None, None,
                                        "Object key [x-api-key] is mandatory",
                                        {'x-api-key': 'Object key [x-api-key] is mandatory'})
        if not self._auth(api_key):
            return self.respon_messages(401, False, None, None,
                                        "Unauthorized user", {'x-api-key': 'Unauthorized user'})
        return None

    def _parse_data_array(self):
        payload = request.httprequest.get_json(silent=True) or {}
        raw = payload.get("data", payload)
        if isinstance(raw, dict):
            return [raw]
        if isinstance(raw, list):
            return raw
        raise UserError("Provide a JSON body with 'data' as an array or a single object")

    @http.route("/ics/dms/v1/coa/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_coa(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()

            ResCompany = request.env["res.company"].sudo()
            Account = request.env["account.account"].sudo()
            Currency = request.env["res.currency"].sudo()

            all_companies = ResCompany.search([])
            if not all_companies:
                raise UserError("No companies found in this database.")

            if "company_id" in Account._fields:
                company_field = "company_id"
            elif "company_ids" in Account._fields:
                company_field = "company_ids"
            else:
                raise UserError("Model account.account has no company field (company_id/company_ids).")

            results = []

            def _currency_id(code):
                if not code:
                    return False
                cur = Currency.search([("name", "=", code)], limit=1)
                return cur.id or False

            all_company_ids = all_companies.ids
            global_map = {}

            all_coa = Account.with_context(
                allowed_company_ids=all_company_ids,
                active_test=False
            ).search([])

            for rec in all_coa:
                if not rec.code:
                    continue

                if company_field == "company_id":
                    global_map.setdefault(rec.code, {})[rec.company_id.id] = rec
                else:
                    for comp in rec.company_ids:
                        global_map.setdefault(rec.code, {})[comp.id] = rec

            for idx, params in enumerate(items, start=1):
                if not isinstance(params, dict):
                    raise UserError(f"Invalid item at index {idx}: must be object")
                
                code = params.get("code")
                name = params.get("name")

                if not code:
                    raise UserError("Field 'code' is required.")
                if not name:
                    raise UserError("Field 'name' is required.")

                atpm_id = params.get("atpm_id")
                user_type_id = params.get("type_id")
                currency_id = _currency_id(params.get("currency"))
                external_id = params.get("external_id") or ""
                account_type = params.get("account_type")

                base_vals = {
                    "name": name,
                    "code": code,
                    "account_type": account_type,
                    "atpm_id": atpm_id,
                    "x_code": code,
                    "x_name": name,
                    "reconcile": params.get("reconcile"),
                    "deprecated": params.get("deprecated"),
                    "note": params.get("note") or "",
                    "internal_group": params.get("internal_group"),
                    "include_initial_balance": params.get("include_initial_balance"),
                    "root_id": int(params["root_id"]) if params.get("root_id") else False,
                    "currency_id": int(params["currency_id"]) if params.get("currency_id") else False,
                    "group_id": int(params["group_id"]) if params.get("group_id") else False,
                }

                if user_type_id:
                    base_vals["user_type_id"] = int(user_type_id)

                if params.get("tag_ids"):
                    base_vals["tag_ids"] = [(6, 0, params["tag_ids"])]

                if params.get("tax_ids"):
                    base_vals["tax_ids"] = [(6, 0, params["tax_ids"])]

                if params.get("allowed_journal_ids"):
                    base_vals["allowed_journal_ids"] = [(6, 0, params["allowed_journal_ids"])]

                total_updated = 0
                total_created = 0

                for comp in all_companies:
                    ctx = {
                        "force_company": comp.id,
                        "allowed_company_ids": [comp.id],
                    }

                    AccountC = Account.with_context(**ctx).sudo()

                    ext_company = f"{external_id}::c{comp.id}" if external_id else False

                    vals_company = dict(base_vals)

                    if "x_external_id" in Account._fields and ext_company:
                        vals_company["x_external_id"] = ext_company

                    if company_field == "company_id":
                        vals_company["company_id"] = comp.id
                    else:
                        vals_company["company_ids"] = [(6, 0, [comp.id])]

                    rec = False

                    if company_field == "company_id":
                        rec = AccountC.search([
                            ("code", "=", code),
                            ("company_id", "=", comp.id)
                        ], limit=1)
                    else:
                        rec = AccountC.search([
                            ("code", "=", code),
                            ("company_ids", "in", [comp.id])
                        ], limit=1)

                    if rec:
                        rec.with_context(
                            dms_skip_outbound=True,
                            force_company=comp.id,
                            allowed_company_ids=[comp.id],
                        ).write(vals_company)
                        total_updated += 1

                    elif code in global_map and comp.id not in global_map.get(code, {}):
                        existing_for_other = next(iter(global_map[code].values()))

                        write_vals = dict(base_vals)
                        if "x_external_id" in Account._fields and ext_company:
                            write_vals["x_external_id"] = ext_company

                        if company_field == "company_ids":
                            write_vals["company_ids"] = [(4, comp.id)]

                        existing_for_other.with_context(
                            dms_skip_outbound=True,
                            force_company=comp.id,
                            allowed_company_ids=[comp.id],
                        ).write(write_vals)
                        global_map.setdefault(code, {})[comp.id] = existing_for_other
                        total_updated += 1

                    else:
                        AccountC.with_context(dms_skip_outbound=True).create(vals_company)
                        global_map.setdefault(code, {})[comp.id] = rec
                        total_created += 1

                results.append({
                    "code": code,
                    "name": name,
                    "updated": total_updated,
                    "created": total_created,
                })

            request.env.cr.commit()

            return self.respon_messages(
                200,
                True,
                results,
                None,
                "COA synced successfully across all companies."
            )

        except UserError as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})
        
    @http.route("/ics/dms/v1/coa-company/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_coa_company(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            payload = request.httprequest.get_json(silent=True) or {}

            raw_items = payload.get("data", payload)

            company_id = payload.get("company_id") or payload.get("company")
            if not company_id:
                raise UserError("Field 'company_id' is required.")

            company_id = int(company_id)

            Company = request.env["res.company"].sudo()
            company = Company.browse(company_id)
            if not company.exists():
                raise UserError(f"Company not found: {company_id}")

            if isinstance(raw_items, dict) and "code" in raw_items:
                items = [raw_items]
            elif isinstance(raw_items, list):
                items = raw_items
            else:
                raise UserError("Invalid payload. Expected 'data' as list or single object.")

            Account = request.env["account.account"].sudo()
            Currency = request.env["res.currency"].sudo()

            if "company_id" in Account._fields:
                company_field = "company_id"
            elif "company_ids" in Account._fields:
                company_field = "company_ids"
            else:
                raise UserError("Model account.account has no company field (company_id/company_ids).")

            def _currency_id(code):
                if not code:
                    return False
                cur = Currency.search([("name", "=", code)], limit=1)
                return cur.id or False

            results = []

            for idx, params in enumerate(items, start=1):
                if not isinstance(params, dict):
                    raise UserError(f"Invalid item at index {idx}: must be object")

                code = params.get("code")
                name = params.get("name")

                if not code:
                    raise UserError("Field 'code' is required.")
                if not name:
                    raise UserError("Field 'name' is required.")

                external_id = params.get("external_id") or ""
                ext_company = f"{external_id}::c{company.id}" if external_id else False

                base_vals = {
                    "name": name,
                    "code": code,
                    "account_type": params.get("account_type"),
                    "atpm_id": params.get("atpm_id"),
                    "x_code": code,
                    "x_name": name,
                    "reconcile": params.get("reconcile"),
                    "deprecated": params.get("deprecated"),
                    "note": params.get("note") or "",
                    "internal_group": params.get("internal_group"),
                    "include_initial_balance": params.get("include_initial_balance"),
                    "root_id": int(params["root_id"]) if params.get("root_id") else False,
                    "currency_id": _currency_id(params.get("currency")),
                    "group_id": int(params["group_id"]) if params.get("group_id") else False,
                }

                if params.get("type_id"):
                    base_vals["user_type_id"] = int(params["type_id"])

                if params.get("tag_ids"):
                    base_vals["tag_ids"] = [(6, 0, params["tag_ids"])]

                if params.get("tax_ids"):
                    base_vals["tax_ids"] = [(6, 0, params["tax_ids"])]

                if params.get("allowed_journal_ids"):
                    base_vals["allowed_journal_ids"] = [(6, 0, params["allowed_journal_ids"])]

                # company context
                ctx = {
                    "force_company": company.id,
                    "allowed_company_ids": [company.id],
                }
                AccountC = Account.with_context(**ctx).sudo()

                vals_company = dict(base_vals)

                if "x_external_id" in Account._fields and ext_company:
                    vals_company["x_external_id"] = ext_company

                if company_field == "company_id":
                    vals_company["company_id"] = company.id
                else:
                    vals_company["company_ids"] = [(6, 0, [company.id])]

                if company_field == "company_id":
                    rec = AccountC.search([
                        ("code", "=", code),
                        ("company_id", "=", company.id),
                    ], limit=1)
                else:
                    rec = AccountC.search([
                        ("code", "=", code),
                        ("company_ids", "in", [company.id]),
                    ], limit=1)

                if rec:
                    rec.with_context(dms_skip_outbound=True).write(vals_company)
                    action = "updated"
                else:
                    rec = AccountC.with_context(dms_skip_outbound=True).create(vals_company)
                    action = "created"

                results.append({
                    "action": action,
                    "company_id": company.id,
                    "code": rec.code,
                    "name": rec.name,
                    "id": rec.id,
                    "x_external_id": getattr(rec, "x_external_id", False),
                })

            request.env.cr.commit()

            return self.respon_messages(
                200,
                True,
                results,
                None,
                f"COA upserted successfully for company {company.name} (ID {company.id})."
            )

        except UserError as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})

    @http.route("/ics/dms/v1/tax/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_tax(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            Tax = request.env["account.tax"].sudo()
            TaxGroup = request.env["account.tax.group"].sudo()
            Account = request.env["account.account"].sudo()
            Tag = request.env["account.account.tag"].sudo()
            Company = request.env["res.company"].sudo()
            Country = request.env["res.country"].sudo()

            fallback_country = Country.search([], limit=1)
            results = []

            for params in items:
                ext = params.get("external_id") or ""
                name = params.get("name")
                amount = params.get("amount", 0.0)
                atpm_id = params.get("atpm_id", 0)
                amount_type = params.get("amount_type", "percent")
                type_tax_use = params.get("type_tax_use", "sale")
                active = params.get("active", True)
                tax_scope = params.get("tax_scope") or ""
                description = params.get("description") or ""
                invoice_label = params.get("invoice_label") or ""
                country_id = params.get("country_id") or False

                for company in Company.search([]):
                    ctx = dict(request.env.context, force_company=company.id)
                    TaxC = Tax.with_context(**ctx).sudo()
                    TaxGroupC = TaxGroup.with_context(**ctx).sudo()
                    AccountC = Account.with_context(**ctx).sudo()
                    TagC = Tag.with_context(**ctx).sudo()

                    tax_group = TaxGroupC.search([
                        ("company_id", "=", company.id),
                        ("country_id", "=", country_id),
                    ], limit=1)
                    if not tax_group:
                        tax_group = TaxGroupC.create({
                            "name": f"Default Tax Group - {company.name}",
                            "company_id": company.id,
                            "country_id": country_id,
                        })

                    ext_company = f"{ext}::c{company.id}"

                    vals = {
                        "name": name,
                        "amount": amount,
                        "amount_type": amount_type,
                        "type_tax_use": type_tax_use,
                        "active": active,
                        "company_id": company.id,
                        "tax_group_id": tax_group.id,
                        "country_id": country_id,
                        "x_external_id": ext_company,
                        "atpm_id": atpm_id,
                        "tax_scope": tax_scope,
                        "description": description,
                        "invoice_label": invoice_label,
                    }

                    tax = TaxC.search([
                        ("x_external_id", "=", ext_company),
                        ("type_tax_use", "=", type_tax_use),
                        ("company_id", "=", company.id)
                    ], limit=1)

                    if tax:

                        tax.write({
                            "name": name,
                            "amount": amount,
                            "amount_type": amount_type,
                            "type_tax_use": type_tax_use,
                            "active": active,
                            "tax_group_id": tax_group.id,
                            "country_id": country_id,
                            "x_external_id": ext_company,
                            "atpm_id": atpm_id,
                            "tax_scope": tax_scope,
                            "description": description,
                            "invoice_label": invoice_label,
                        })
                    
                        action = "updated"
                    else:
                        tax = TaxC.create(vals)
                        action = "created"

                    def _build_lines(lines_data, want_type):
                        """
                        want_type = 'base' or 'tax'
                        """
                        res = []
                        for l in (lines_data or []):
                            acc = None
                            acc_ext = l.get("account_external_id")
                            if acc_ext:
                                acc_full = f"{acc_ext}::c{company.id}"
                                acc = AccountC.search([("x_external_id", "=", acc_full)], limit=1)

                            tag_ids = []
                            if l.get("tag_external_ids"):
                                tag_ids = TagC.search([
                                    ("x_external_id", "in", l.get("tag_external_ids"))
                                ]).ids

                            res.append({
                                "repartition_type": want_type,
                                "factor_percent": l.get("factor_percent", 100.0),
                                "account_id": acc.id if acc else None,
                                "tag_ids": [(6, 0, tag_ids)] if tag_ids else [],
                            })
                        return res

                    raw_invoice = params.get("invoice_repartition_lines") or []
                    raw_refund  = params.get("refund_repartition_lines") or []

                    invoice_base = _build_lines([l for l in raw_invoice if not l.get("account_external_id")], "base")
                    invoice_tax  = _build_lines([l for l in raw_invoice if l.get("account_external_id")], "tax")

                    refund_base  = _build_lines([l for l in raw_refund if not l.get("account_external_id")], "base")
                    refund_tax   = _build_lines([l for l in raw_refund if l.get("account_external_id")], "tax")


                    def _normalize(lines_base, lines_tax):
                        base = lines_base[:1] or [{
                            "repartition_type": "base",
                            "factor_percent": 100.0,
                            "account_id": None,
                            "tag_ids": [],
                        }]

                        tax = lines_tax[:1] or [{
                            "repartition_type": "tax",
                            "factor_percent": 100.0,
                            "account_id": None,
                            "tag_ids": [],
                        }]

                        return [(0, 0, base[0]), (0, 0, tax[0])]

                    invoice_lines = _normalize(invoice_base, invoice_tax)
                    refund_lines  = _normalize(refund_base, refund_tax)

                    if not any(line[2]["repartition_type"] == "base" for line in invoice_lines):
                        invoice_lines.insert(0, (0, 0, {"repartition_type": "base", "factor_percent": 100.0}))
                    if not any(line[2]["repartition_type"] == "tax" for line in invoice_lines):
                        invoice_lines.append((0, 0, {"repartition_type": "tax", "factor_percent": 100.0}))
                    if not any(line[2]["repartition_type"] == "base" for line in refund_lines):
                        refund_lines.insert(0, (0, 0, {"repartition_type": "base", "factor_percent": 100.0}))
                    if not any(line[2]["repartition_type"] == "tax" for line in refund_lines):
                        refund_lines.append((0, 0, {"repartition_type": "tax", "factor_percent": 100.0}))

                    tax.write({
                        "invoice_repartition_line_ids": [(5, 0, 0)] + invoice_lines,
                        "refund_repartition_line_ids": [(5, 0, 0)] + refund_lines,
                    })

                    results.append({
                        "company": company.name,
                        "tax_name": tax.name,
                        "action": action,
                        "invoice_lines": len(tax.invoice_repartition_line_ids),
                        "refund_lines": len(tax.refund_repartition_line_ids),
                    })

            request.env.cr.commit()
            return self.respon_messages(200, True, results, None, "Taxes created/updated successfully for all companies")

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})
        
    @http.route("/ics/dms/v1/tax-company/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_tax_company(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            payload = request.httprequest.get_json(silent=True) or {}
            raw_items = payload.get("data", payload)

            company_id = payload.get("company_id")
            if not company_id:
                raise UserError("Field 'company_id' is required")

            company = request.env["res.company"].sudo().browse(int(company_id))
            if not company.exists():
                raise UserError(f"Company not found: {company_id}")

            if isinstance(raw_items, dict):
                items = [raw_items]
            elif isinstance(raw_items, list):
                items = raw_items
            else:
                raise UserError("Invalid payload format")

            Tax = request.env["account.tax"].sudo()
            TaxGroup = request.env["account.tax.group"].sudo()
            Account = request.env["account.account"].sudo()
            Tag = request.env["account.account.tag"].sudo()

            ctx = dict(request.env.context, force_company=company.id, allowed_company_ids=[company.id])
            TaxC = Tax.with_context(**ctx)
            TaxGroupC = TaxGroup.with_context(**ctx)
            AccountC = Account.with_context(**ctx)
            TagC = Tag.with_context(**ctx)

            results = []

            for params in items:
                ext = params.get("external_id") or ""
                ext_company = f"{ext}::c{company.id}"

                name = params.get("name")
                amount = params.get("amount", 0.0)
                amount_type = params.get("amount_type", "percent")
                type_tax_use = params.get("type_tax_use", "sale")

                tax_group = TaxGroupC.search([
                    ("company_id", "=", company.id),
                    ("country_id", "=", params.get("country_id")),
                ], limit=1)

                if not tax_group:
                    tax_group = TaxGroupC.create({
                        "name": f"Default Tax Group - {company.name}",
                        "company_id": company.id,
                        "country_id": params.get("country_id"),
                    })

                vals = {
                    "name": name,
                    "amount": amount,
                    "amount_type": amount_type,
                    "type_tax_use": type_tax_use,
                    "active": params.get("active", True),
                    "company_id": company.id,
                    "tax_group_id": tax_group.id,
                    "country_id": params.get("country_id"),
                    "x_external_id": ext_company,
                    "atpm_id": params.get("atpm_id"),
                    "tax_scope": params.get("tax_scope") or "",
                    "description": params.get("description") or "",
                    "invoice_label": params.get("invoice_label") or "",
                }

                tax = TaxC.search([
                    ("x_external_id", "=", ext_company),
                    ("company_id", "=", company.id),
                    ("type_tax_use", "=", type_tax_use),
                ], limit=1)

                if tax:
                    tax.write(vals)
                    action = "updated"
                else:
                    tax = TaxC.create(vals)
                    action = "created"

                # ---------- repartition lines ----------
                def _build_lines(lines, rtype):
                    res = []
                    for l in lines or []:
                        acc = None
                        if l.get("account_external_id"):
                            acc = AccountC.search([
                                ("x_external_id", "=", f"{l['account_external_id']}::c{company.id}")
                            ], limit=1)

                        tag_ids = []
                        if l.get("tag_external_ids"):
                            tag_ids = TagC.search([
                                ("x_external_id", "in", l["tag_external_ids"])
                            ]).ids

                        res.append({
                            "repartition_type": rtype,
                            "factor_percent": l.get("factor_percent", 100.0),
                            "account_id": acc.id if acc else None,
                            "tag_ids": [(6, 0, tag_ids)] if tag_ids else [],
                        })
                    return res

                def _normalize(base, tax):
                    base = base[:1] or [{
                        "repartition_type": "base",
                        "factor_percent": 100.0,
                    }]
                    tax = tax[:1] or [{
                        "repartition_type": "tax",
                        "factor_percent": 100.0,
                    }]
                    return [(0, 0, base[0]), (0, 0, tax[0])]

                invoice_lines = _normalize(
                    _build_lines([l for l in params.get("invoice_repartition_lines", []) if not l.get("account_external_id")], "base"),
                    _build_lines([l for l in params.get("invoice_repartition_lines", []) if l.get("account_external_id")], "tax"),
                )

                refund_lines = _normalize(
                    _build_lines([l for l in params.get("refund_repartition_lines", []) if not l.get("account_external_id")], "base"),
                    _build_lines([l for l in params.get("refund_repartition_lines", []) if l.get("account_external_id")], "tax"),
                )

                tax.write({
                    "invoice_repartition_line_ids": [(5, 0, 0)] + invoice_lines,
                    "refund_repartition_line_ids": [(5, 0, 0)] + refund_lines,
                })

                results.append({
                    "tax": tax.name,
                    "company": company.name,
                    "action": action,
                })

            request.env.cr.commit()
            return self.respon_messages(200, True, results, None, "Taxes synced for company")

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})

    @http.route("/ics/dms/v1/journal/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_journal(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            Journal = request.env["account.journal"].sudo()
            Company = request.env["res.company"].sudo()
            Currency = request.env["res.currency"].sudo()
            Account = request.env["account.account"].sudo()

            all_companies = Company.search([])
            if not all_companies:
                raise UserError("No companies found in this database.")

            results = []

            for idx, params in enumerate(items, start=1):
                if not isinstance(params, dict):
                    raise UserError(f"Invalid item at index {idx}: must be object")

                name = params.get("name")
                code = params.get("code")
                j_type = params.get("type")
                active = params.get("active", True)
                currency_code = params.get("currency")

                if not name:
                    raise UserError("Field 'name' is required.")
                if not code:
                    raise UserError("Field 'code' is required.")

                for comp in all_companies:
                    default_account_id = False
                    suspense_account_id = False
                    profit_account_id = False
                    loss_account_id = False

                                
                    default_acc_ext = params.get("default_account_external_id")
                    if default_acc_ext:
                        full_acc_ext = f"{default_acc_ext}::c{comp.id}"
                        default_account = Account.search(
                            [("x_external_id", "=", full_acc_ext)], limit=1
                        )
                        if default_account:
                            default_account_id = default_account.id

                    suspense_acc_ext = params.get("suspense_account_external_id")
                    if suspense_acc_ext:
                        full_acc_ext = f"{suspense_acc_ext}::c{comp.id}"
                        suspense_account = Account.search(
                            [("x_external_id", "=", full_acc_ext)], limit=1
                        )
                        if suspense_account:
                            suspense_account_id = suspense_account.id

                    profit_acc_ext = params.get("profit_account_external_id")
                    if profit_acc_ext:
                        full_acc_ext = f"{profit_acc_ext}::c{comp.id}"
                        profit_account = Account.search(
                            [("x_external_id", "=", full_acc_ext)], limit=1
                        )
                        if profit_account:
                            profit_account_id = profit_account.id

                    loss_acc_ext = params.get("loss_account_external_id")
                    if loss_acc_ext:
                        full_acc_ext = f"{loss_acc_ext}::c{comp.id}"
                        loss_account = Account.search(
                            [("x_external_id", "=", full_acc_ext)], limit=1
                        )
                        if loss_account:
                            loss_account_id = loss_account.id

                    vals = {
                        "name": name,
                        "code": code,
                        "type": j_type,
                        "active": active,
                        "company_id": comp.id,
                        "atpm_id": params.get("atpm_id") or None,
                        "x_external_id": params.get("external_id") and f"{params['external_id']}::c{comp.id}" or "",
                        "default_account_id": default_account_id,
                        "suspense_account_id": suspense_account_id,
                        "profit_account_id": profit_account_id,
                        "loss_account_id": loss_account_id,
                    }

                    if currency_code:
                        currency = Currency.search([("name", "=", currency_code)], limit=1)
                        if not currency:
                            raise UserError(f"Currency '{currency_code}' not found.")
                        vals["currency_id"] = currency.id

                    rec = None
                    domain = []
                    if vals.get("x_external_id"):
                        domain = [("x_external_id", "=", vals["x_external_id"])]
                    else:
                        domain = [("code", "=", code), ("company_id", "=", comp.id)]

                    rec = Journal.search(domain, limit=1)

                    if rec:
                        rec.with_context(dms_skip_outbound=True).write(vals)
                        action = "updated"
                    else:
                        dup = Journal.search([
                            ("code", "=", code),
                            ("company_id", "=", comp.id),
                            ("x_external_id", "=", False)
                        ], limit=1)
                        if dup:
                            dup.with_context(dms_skip_outbound=True).write(vals)
                            rec = dup
                            action = "linked"
                        else:
                            rec = Journal.with_context(dms_skip_outbound=True).create(vals)
                            action = "created"

                    incoming_lines = params.get("incoming_payment_lines", [])
                    outgoing_lines = params.get("outgoing_payment_lines", [])

                    PaymentMethodLine = request.env["account.payment.method.line"].sudo()
                    PaymentMethod = request.env["account.payment.method"].sudo()

                    def _resolve_account(account_ext):
                        """Find the account.account by x_external_id in current company."""
                        if not account_ext:
                            return False
                        full_acc_ext = f"{account_ext}::c{comp.id}"
                        account = Account.search([("x_external_id", "=", full_acc_ext)], limit=1)
                        
                        return account.id if account else False

                    def _upsert_payment_line(line_data, is_incoming):
                        """Create or update account.payment.method.line for the journal."""
                        name = line_data.get("name")
                        code = line_data.get("code")
                        payment_type = line_data.get("payment_type", "inbound" if is_incoming else "outbound")
                        account_ext = line_data.get("account_external_id")

                        if not name:
                            return None

                        method_domain = [("code", "=", code)]
                        if payment_type:
                            method_domain.append(("payment_type", "=", payment_type))

                        method = PaymentMethod.search(method_domain, limit=1)
                        if not method:
                            method = PaymentMethod.create({
                                "name": name,
                                "code": code or name.lower().replace(" ", "_"),
                                "payment_type": payment_type,
                            })

                        account_id = _resolve_account(account_ext)

                        domain = [("journal_id", "=", rec.id), ("payment_method_id", "=", method.id)]
                        line_rec = PaymentMethodLine.search(domain, limit=1)

                        vals = {
                            "journal_id": rec.id,
                            "payment_method_id": method.id,
                        }

                        if account_id:
                            if "payment_account_id" in PaymentMethodLine._fields:
                                vals["payment_account_id"] = account_id
                            elif "default_account_id" in PaymentMethodLine._fields:
                                vals["default_account_id"] = account_id

                        if line_rec:
                            line_rec.with_context(dms_skip_outbound=True).write(vals)
                        else:
                            PaymentMethodLine.with_context(dms_skip_outbound=True).create(vals)

                    for l in incoming_lines:
                        _upsert_payment_line(l, is_incoming=True)

                    for l in outgoing_lines:
                        _upsert_payment_line(l, is_incoming=False)

                    results.append({
                        "action": action,
                        "id": rec.id,
                        "name": rec.name,
                        "code": rec.code,
                        "type": rec.type,
                        "company_id": comp.id,
                        "company_name": comp.name,
                    })

            return self.respon_messages(200, True, results, None, "Journals upserted per company successfully")

        except UserError as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})
    

    @http.route("/ics/dms/v1/product_category/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_product_category(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            Category = request.env["product.category"].sudo()
            Account = request.env["account.account"].sudo()
            Company = request.env["res.company"].sudo()
            Journal = request.env["account.journal"].sudo()

            results = []

            for idx, params in enumerate(items, start=1):
                if not isinstance(params, dict):
                    raise UserError(f"Invalid item at index {idx}: must be object")

                external_id = params.get("external_id")
                name = params.get("name") or _("Unnamed Category")

                category = Category.search([("atpm_id", "=", params.get("atpm_id"))], limit=1)
                if not category:
                    category = Category.create({
                        "name": name,
                        "x_external_id": external_id,
                        "atpm_id": params.get("atpm_id") or None,
                        "commercial_category": params.get("commercial_category") or "none",
                    })

                for company in Company.search([]):
                    env_company = request.env["product.category"].with_company(company).sudo()

                    def _find_account_by_external(ext_key):
                        if not ext_key:
                            return False
                        search_key = f"{ext_key}::c{company.id}"
                        return Account.search([("x_external_id", "=", search_key)], limit=1)

                    def _find_journal_by_external(ext_key):
                        if not ext_key:
                            return False
                        search_key = f"{ext_key}::c{company.id}"
                        return Journal.search([("x_external_id", "=", search_key)], limit=1)

                    downpayment_acc = _find_account_by_external(params.get("downpayment_account_external_id"))
                    stock_valuation_acc = _find_account_by_external(params.get("stock_valuation_account_external_id"))
                    stock_input_acc = _find_account_by_external(params.get("stock_input_account_external_id"))
                    stock_output_acc = _find_account_by_external(params.get("stock_output_account_external_id"))
                    stock_journal = _find_journal_by_external(params.get("stock_journal_external_id"))
                    income_acc = _find_account_by_external(params.get("income_account_external_id"))
                    expense_acc = _find_account_by_external(params.get("expense_account_external_id"))

                    vals = {
                        "name": name,
                        "parent_id": Category.sudo().search(
                            [("x_external_id", "=", params.get("parent_external_id"))],
                            limit=1
                        ).id if params.get("parent_external_id") else category.parent_id.id,
                        "property_cost_method": params.get("property_cost_method") or category.property_cost_method,
                        "property_valuation": params.get("property_valuation") or category.property_valuation,
                        "commercial_category": params.get("commercial_category") or "none",
                        "x_external_id": external_id,
                        "atpm_id": params.get("atpm_id") or None,
                    }

                    if downpayment_acc:
                        vals["property_account_downpayment_categ_id"] = downpayment_acc.id
                    if stock_valuation_acc:
                        vals["property_stock_valuation_account_id"] = stock_valuation_acc.id
                    if stock_input_acc:
                        vals["property_stock_account_input_categ_id"] = stock_input_acc.id
                    if stock_output_acc:
                        vals["property_stock_account_output_categ_id"] = stock_output_acc.id
                    if stock_journal:
                        vals["property_stock_journal"] = stock_journal.id
                    if income_acc:
                        vals["property_account_income_categ_id"] = income_acc.id
                    if expense_acc:
                        vals["property_account_expense_categ_id"] = expense_acc.id

                    env_company.browse(category.id).write(vals)

                results.append({
                    "id": category.id,
                    "name": category.name,
                    "external_id": external_id,
                    "companies_updated": Company.search_count([]),
                })

            return self.respon_messages(
                200, True, results, None,
                "Product categories created/updated successfully for all companies"
            )

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

    @http.route("/ics/dms/v1/product_attribute/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_product_attribute(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad: return bad
            items = self._parse_data_array()
            res = self._bulk_upsert("product_attribute", items)
            return self.respon_messages(200, True, res, None, "Product attributes upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

    @http.route("/ics/dms/v1/uom_category/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_uom_category(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad: return bad
            items = self._parse_data_array()
            res = self._bulk_upsert("uom_category", items)
            return self.respon_messages(200, True, res, None, "UoM categories upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

    @http.route("/ics/dms/v1/uom/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_uom(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad: return bad
            items = self._parse_data_array()
            res = self._bulk_upsert("uom", items)
            return self.respon_messages(200, True, res, None, "UoM upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})


    def _upsert_product_template(self, vals):
        env = request.env
        ProductTemplate = env['product.template'].sudo()
        Product = env['product.product'].sudo()
        Pack = env['pack.products'].sudo()
        Company = env['res.company'].sudo().search([])

        ext_id = vals.get("external_id")
        is_pack_flag = vals.get("is_pack", False)
        results = []

        for company in Company:

            category_id = self._get_id_by_external_id("product.category", vals.get("category_external_id"))
            uom_id = self._get_id_by_external_id("uom.uom", vals.get("uom_external_id"))
            uom_po_id = self._get_id_by_external_id("uom.uom", vals.get("uom_po_external_id"))

            template_vals = {
                "name": vals.get("name"),
                "default_code": vals.get("default_code"),
                "type": vals.get("type", "product"),
                "create_repair": vals.get("create_repair", False),
                "x_external_id": f"{ext_id}::c{company.id}",
                "atpm_id": vals.get("atpm_id"),
                "categ_id": category_id,
                "uom_id": uom_id,
                "uom_po_id": uom_po_id,
                "standard_price": vals.get("list_price", 0.0),
                "is_storable": vals.get("is_storable"),
                "invoice_policy": vals.get("invoice_policy", "order"),
                "purchase_method": vals.get("purchase_method", "receive"),
                "commercial_category": vals.get("commercial_category"),
                "is_pack": False,
                "lot_valuated": vals.get("lot_valuated", False),
                "tracking": vals.get("track_inventory_mode"),
                "company_id": company.id,
            }

            sale_tax_ids = self._resolve_tax_ids_company(
                vals.get("customer_taxes", []),
                company.id,
                tax_type="sale"
            )

            purchase_tax_ids = self._resolve_tax_ids_company(
                vals.get("vendor_taxes", []),
                company.id,
                tax_type="purchase"
            )

            if sale_tax_ids:
                template_vals["taxes_id"] = [(6, 0, sale_tax_ids)]

            if purchase_tax_ids:
                template_vals["supplier_taxes_id"] = [(6, 0, purchase_tax_ids)]

            template = ProductTemplate.search([("x_external_id", "=", f"{ext_id}::c{company.id}")], limit=1)
            if template:
                template.with_company(company).write(template_vals)

                self._set_standard_price_all_companies(
                    template,
                    vals.get("list_price", 0.0)
                )

                action = "updated"
            else:
                template = ProductTemplate.with_company(company).create(template_vals)

                self._set_standard_price_all_companies(
                    template,
                    vals.get("list_price", 0.0)
                )

                action = "created"

            variant = template.product_variant_id
            variant.write({
                "x_external_id": f"{vals['product_external_id']}::c{company.id}",
                "atpm_id": vals.get("product_atpm_id"),
                "barcode": vals.get("barcode"),
                "default_code": vals.get("default_code"),
            })

        return results

    def _upsert_product_variant_all_companies(self, params):
        Product = request.env["product.product"].sudo()
        ProductTemplate = request.env["product.template"].sudo()
        Company = request.env["res.company"].sudo().search([])

        base_external_id = params.get("external_id")
        if not base_external_id:
            raise UserError("external_id is required for product variant")

        results = []

        for company in Company:
            ctx = {
                "force_company": company.id,
                "allowed_company_ids": [company.id],
            }

            tmpl_ext = f"{params.get('template_external_id')}::c{company.id}"
            template = ProductTemplate.with_context(**ctx).search(
                [("x_external_id", "=", tmpl_ext)],
                limit=1
            )

            if not template:
                continue

            ext_company = f"{base_external_id}::c{company.id}"

            vals = {
                "name": params.get("name"),
                "default_code": params.get("default_code"),
                "barcode": params.get("barcode"),
                "active": params.get("active", True),
                "x_external_id": ext_company,
                "atpm_id": params.get("atpm_id"),
                "company_id": company.id,
            }

            variant = Product.with_context(**ctx).search(
                [("product_tmpl_id", "=", template.id)],
                limit=1
            )

            if variant:
                variant.write(vals)
                action = "updated"
            else:
                variant = Product.with_context(**ctx).create(vals)
                action = "created"

            results.append({
                "company": company.name,
                "company_id": company.id,
                "variant_id": variant.id,
                "external_id": ext_company,
                "action": action,
            })

        return results
    
    def _resolve_tax_ids_company(self, tax_list, company_id, tax_type="sale"):
        """Resolve tax IDs for a specific company."""
        tax_ids = []
        Tax = request.env["account.tax"].sudo().with_context(force_company=company_id, allowed_company_ids=[company_id])
        for tax in tax_list:
            ext_id = tax.get("tax_external_id")
            if ext_id:
                full_ext_id = f"{ext_id}::c{company_id}"
                tax_rec = Tax.search([
                    ("x_external_id", "=", full_ext_id),
                    ("type_tax_use", "=", tax_type)
                ], limit=1)
                if tax_rec:
                    tax_ids.append(tax_rec.id)
        return tax_ids
    
    def _set_standard_price_all_companies(self, template, list_price):
        Product = request.env["product.product"].sudo()
        companies = request.env["res.company"].sudo().search([])

        for company in companies:
            ctx = {
                "force_company": company.id,
                "allowed_company_ids": [company.id],
            }

            tmpl = template.with_context(**ctx)
            if not tmpl.exists():
                continue

            variant = Product.with_context(**ctx).search(
                [("product_tmpl_id", "=", tmpl.id)],
                limit=1
            )

            if variant:
                variant.write({"standard_price": list_price})

    def _get_id_by_external_id(self, model_name, external_id):
        if not external_id:
            return False
        ref_model = request.env[model_name].sudo()
        rec = ref_model.search([("x_external_id", "=", external_id)], limit=1)
        return rec.id if rec else False

    def _resolve_tax_ids(self, tax_list, tax_type="sale"):
        tax_ids = []
        Tax = request.env["account.tax"].sudo()
        current_company_id = request.env.company.id

        for tax in tax_list:
            ext_id = tax.get("tax_external_id")
            if ext_id:
                full_ext_id = f"{ext_id}::c{current_company_id}"
                tax_rec = Tax.search([
                    ("x_external_id", "=", full_ext_id),
                    ("type_tax_use", "=", tax_type)
                ], limit=1)
                if tax_rec:
                    tax_ids.append(tax_rec.id)
        return tax_ids

    @http.route("/ics/dms/v1/product_template/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_product_template(self, **kw):
        try:
            self._auth_header_or_401()
            items = self._parse_data_array()

            results = []
            for item in items:
                res = self._upsert_product_template(item)
                results.append(res)

            return self.respon_messages(200, True, results, None, "Product templates upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})
        
    @http.route("/ics/dms/v1/product_pack/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_product_pack(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            res = self._bulk_upsert("product_pack", items)
            return self.respon_messages(200, True, res, None, "Product packs upserted successfully")

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})


    @http.route("/ics/dms/v1/product/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_product(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            results = []

            for item in items:
                res = self._upsert_product_variant_all_companies(item)
                results.append(res)

            return self.respon_messages(
                200, True, results, None,
                "Product variants upserted successfully for all companies"
            )

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

    @http.route("/ics/dms/v1/warranty_group/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_warranty_group(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            WarrantyGroup = request.env["warranty.group"].sudo()
            WarrantyComponent = request.env["warranty.component"].sudo()
            Company = request.env["res.company"].sudo().search([])

            results = []

            for params in items:
                external_id = params.get("external_id")
                name = params.get("name")
                category = params.get("category")
                components = params.get("components", [])

                if not name:
                    raise UserError("Field 'name' is required for warranty group.")

                group_results = []

                for comp in Company:
                    env_c = WarrantyGroup.with_company(comp).sudo()
                    ext_id_company = f"wgrp:imoto_ee_integration:{params.get('atpm_id')}::c{comp.id}"

                    vals = {
                        "name": name,
                        "category": category,
                        "x_external_id": ext_id_company,
                        "atpm_id": params.get("atpm_id"),
                        "company_id": comp.id,
                    }

                    group = env_c.search([("x_external_id", "=", ext_id_company)], limit=1)
                    if group:
                        group.write(vals)
                        action = "updated"
                    else:
                        group = env_c.create(vals)
                        action = "created"

                    comp_results = []
                    for comp_item in components:
                        comp_name = comp_item.get("name")
                        odometer_km = comp_item.get("odometer_km")
                        comp_atpm_id = comp_item.get("atpm_id")
                        comp_ext_company = f"wcomp:imoto_ee_integration:{comp_atpm_id}::c{comp.id}"

                        if not comp_name:
                            continue

                        comp_vals = {
                            "name": comp_name,
                            "odometer_km": odometer_km,
                            "x_external_id": comp_ext_company,
                            "atpm_id": comp_atpm_id,
                            "company_id": comp.id,
                            "warranty_group_id": group.id,
                        }

                        WarrantyComponentC = WarrantyComponent.with_company(comp).sudo()
                        comp_rec = WarrantyComponentC.search([
                            ("x_external_id", "=", comp_ext_company)
                        ], limit=1)

                        if comp_rec:
                            comp_rec.write(comp_vals)
                            comp_action = "updated"
                        else:
                            comp_rec = WarrantyComponentC.create(comp_vals)
                            comp_action = "created"

                        comp_results.append({
                            "company": comp.name,
                            "component_id": comp_rec.id,
                            "name": comp_rec.name,
                            "action": comp_action,
                        })

                    group_results.append({
                        "company": comp.name,
                        "group_id": group.id,
                        "group_name": group.name,
                        "external_id": ext_id_company,
                        "action": action,
                        "category": category,
                        "components": comp_results,
                    })

                results.append({
                    "group_name": name,
                    "per_company": group_results,
                })

            return self.respon_messages(200, True, results, None, "Warranty groups and components created/updated in all companies")

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})
        
    @http.route("/ics/dms/v1/warranty_component/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_warranty_component(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()
            WarrantyComponent = request.env["warranty.component"].sudo()
            WarrantyGroup = request.env["warranty.group"].sudo()
            Company = request.env["res.company"].sudo().search([])

            results = []

            for params in items:
                name = params.get("name")
                odometer_km = params.get("odometer_km")
                group_ext = params.get("group_external_id")
                atpm_id = params.get("atpm_id")

                if not name:
                    raise UserError("Field 'name' is required for warranty component.")

                comp_results = []

                for comp in Company:
                    ext_id_company = f"wcomp:imoto_ee_integration:{atpm_id}::c{comp.id}"

                    WarrantyComponentC = WarrantyComponent.with_company(comp).sudo()
                    WarrantyGroupC = WarrantyGroup.with_company(comp).sudo()

                    group_id = False
                    if group_ext:
                        group_rec = WarrantyGroupC.search([("x_external_id", "=", group_ext)], limit=1)
                        if group_rec:
                            group_id = group_rec.id

                    vals = {
                        "name": name,
                        "odometer_km": odometer_km,
                        "x_external_id": ext_id_company,
                        "atpm_id": atpm_id,
                        "company_id": comp.id,
                        "warranty_group_id": group_id,
                    }

                    rec = WarrantyComponentC.search([("x_external_id", "=", ext_id_company)], limit=1)
                    if rec:
                        rec.write(vals)
                        action = "updated"
                    else:
                        rec = WarrantyComponentC.create(vals)
                        action = "created"

                    comp_results.append({
                        "company": comp.name,
                        "component_id": rec.id,
                        "name": rec.name,
                        "external_id": ext_id_company,
                        "action": action,
                    })

                results.append({
                    "component_name": name,
                    "per_company": comp_results,
                })

            return self.respon_messages(200, True, results, None, "Warranty components created/updated successfully for all companies")

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})

    @http.route("/ics/dms/v1/partner_category/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_partner_category(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad: return bad
            items = self._parse_data_array()
            res = self._bulk_upsert("partner_category", items)
            return self.respon_messages(200, True, res, None, "Partner categories upserted successfully")
        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, False, False, str(e), {'error': str(e)})


    @http.route("/ics/dms/v1/partner/upsert", type="http", auth="public", methods=["POST"], csrf=False)
    def upsert_partner(self, **kw):
        try:
            bad = self._auth_header_or_401()
            if bad:
                return bad

            items = self._parse_data_array()

            Partner = request.env["res.partner"].sudo()
            Company = request.env["res.company"].sudo().search([])

            results = []

            for idx, params in enumerate(items, start=1):
                if not isinstance(params, dict):
                    raise UserError(f"Invalid item at index {idx}: must be object")

                name = params.get("name")
                if not name:
                    raise UserError("Field 'name' is required")

                base_external_id = params.get("external_id") or ""
                atpm_id = params.get("atpm_id")

                item_results = []

                for comp in Company:
                    PartnerC = Partner.with_company(comp).sudo()

                    ext_company = f"{base_external_id}::c{comp.id}" if base_external_id else False

                    domain = [("company_id", "=", comp.id)]
                    if ext_company:
                        domain.append(("x_external_id", "=", ext_company))
                    else:
                        domain.append(("name", "=", name))

                    partner = PartnerC.search(domain, limit=1)

                    vals = {
                        "name": name,
                        "company_id": comp.id,
                        "company_type": params.get("company_type"),
                        "is_company": params.get("is_company", True),
                        "email": params.get("email"),
                        "phone": params.get("phone"),
                        "mobile": params.get("mobile"),
                        "vat": params.get("vat"),
                        "street": params.get("street"),
                        "street2": params.get("street2"),
                        "city": params.get("city"),
                        "zip": params.get("zip"),
                        "website": params.get("website"),
                        "active": params.get("active", True),
                        "atpm_id": atpm_id,
                    }

                    if ext_company:
                        vals["x_external_id"] = ext_company

                    parent_ext = params.get("parent_external_id")
                    if parent_ext:
                        parent_company_ext = f"{parent_ext}::c{comp.id}"
                        parent_partner = PartnerC.search(
                            [("x_external_id", "=", parent_company_ext)],
                            limit=1
                        )
                        if parent_partner:
                            vals["parent_id"] = parent_partner.id

                    if partner:
                        partner.write(vals)
                        action = "updated"
                    else:
                        partner = PartnerC.create(vals)
                        action = "created"

                    item_results.append({
                        "company": comp.name,
                        "company_id": comp.id,
                        "partner_id": partner.id,
                        "external_id": ext_company,
                        "action": action,
                    })

                results.append({
                    "name": name,
                    "external_id": base_external_id,
                    "per_company": item_results,
                })

            return self.respon_messages(
                200,
                True,
                results,
                None,
                "Partners upserted successfully for all companies"
            )

        except UserError as e:
            request.env.cr.rollback()
            return self.respon_messages(400, False, None, None, str(e), {"error": str(e)})

        except Exception as e:
            request.env.cr.rollback()
            return self.respon_messages(500, False, None, None, str(e), {"error": str(e)})


    

    def _auth(self, token):
        user_id = request.env['res.users.apikeys']._check_credentials(scope='rpc', key=token)
        request.update_env(user=user_id)
        return bool(user_id)

    def respon_messages(self, status, success, object_id, name, message, error_field=None):
        return Response(json.dumps({
            'code': status,
            'message': message,
            'data': {} if not success else {'object_id': object_id, 'name': name},
            'error': {
                'field': error_field or {}
            }
        }), status=status, content_type='application/json')
