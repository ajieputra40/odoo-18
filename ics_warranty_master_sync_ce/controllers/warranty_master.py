# -*- coding: utf-8 -*-
import json
import logging
from odoo import http, _
from odoo.http import request, Response

_logger = logging.getLogger(__name__)


def _read_json_payload(kwargs):
    """Compat reader for Odoo 16/17/18 and various clients."""
    # If Odoo already parsed JSON into kwargs (type='json'), use it
    if kwargs:
        return kwargs
    # Odoo 17/18 helper (exists there)
    try:
        data = request.get_json_data(silent=True)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    # Werkzeug fallback
    try:
        data = request.httprequest.get_json(silent=True)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    # Last resort: raw body
    try:
        raw = request.httprequest.get_data(cache=False, as_text=True)
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def require_api_key(func):
    """Ensure the caller supplies a valid API key before executing the endpoint."""

    def wrapper(*args, **kwargs):
        api_key = request.httprequest.headers.get("x-api-key")
        if not api_key:
            return Response(
                json.dumps({"ok": False, "error": "missing_api_key"}),
                status=401,
                content_type="application/json",
            )
        user = request.env["res.users.apikeys"].sudo()._check_credentials(scope="rpc", key=api_key)
        if not user:
            return Response(
                json.dumps({"ok": False, "error": "unauthorized"}),
                status=401,
                content_type="application/json",
            )
        request.update_env(user=user)
        return func(*args, **kwargs)

    return wrapper


class WarrantyMasterController(http.Controller):
    @http.route("/sync/warranty/master", type="json", auth="public", methods=["POST"], csrf=False)
    @require_api_key
    def sync_warranty_master(self, **kwargs):
        payload = _read_json_payload(kwargs)
        if not isinstance(payload, dict):
            return {"ok": False, "error": "invalid_payload"}

        groups = payload.get("groups") or []
        components = payload.get("components") or []

        products = payload.get("products") or []

        result = {
            "ok": True,
            "groups": self._upsert_groups(groups),
            "components": self._upsert_components(components),
        }

        if products:
            result["products"] = self._upsert_products(products)
        _logger.info("Sync result: %s", result)
        return result

    # ------------------------------------------------------------------
    # Upsert helpers
    # ------------------------------------------------------------------
    def _normalize_list(self, value):
        if value is None:
            return []
        if isinstance(value, (set, tuple)):
            return list(value)
        if isinstance(value, list):
            return value
        return [value]

    def _resolve_dealer_companies(self, item):
        Company = request.env["res.company"].sudo()
        dealer_ids = self._normalize_list(item.get("dealer_ids"))
        dealer_external_ids = self._normalize_list(item.get("dealer_external_ids"))

        companies = Company.browse()

        if dealer_ids:
            for dealer_id in dealer_ids:
                parsed_id = self._parse_external_int(dealer_id)
                if parsed_id is not None:
                    if "atpm_id" in Company._fields:
                        companies |= Company.search([("atpm_id", "=", parsed_id)])
                    if "ics_dealer_id" in Company._fields:
                        companies |= Company.search([("ics_dealer_id", "=", parsed_id)])
                    companies |= Company.search([("id", "=", parsed_id)])

        if dealer_external_ids:
            for ext in dealer_external_ids:
                ext = (ext or "").strip()
                if not ext:
                    continue
                if "external_id" in Company._fields:
                    companies |= Company.search([("external_id", "=", ext)])
                if "x_external_id" in Company._fields:
                    companies |= Company.search([("x_external_id", "=", ext)])
                if "ics_dealer_id" in Company._fields:
                    companies |= Company.search([("ics_dealer_id", "=", ext)])

        return companies.exists()

    def _build_company_domain(self, company_id, ext_id=None, name=None):
        base = ("company_id", "=", company_id)
        if ext_id and name:
            return ["&", base, "|", ("atpm_external_id", "=", ext_id), ("name", "=", name)]
        if ext_id:
            return ["&", base, ("atpm_external_id", "=", ext_id)]
        if name:
            return ["&", base, ("name", "=", name)]
        return [base]

    def _upsert_groups(self, items):
        Group = request.env["warranty.group"].sudo().with_context(
            allow_atpm_master_sync=True, active_test=False
        )
        Component = request.env["warranty.component"].sudo().with_context(
            allow_atpm_master_sync=True, active_test=False
        )
        stats = {
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "missing_components": set(),
        }

        for item in items:
            if not isinstance(item, dict):
                stats["skipped"] += 1
                continue

            ext_id = (item.get("external_id") or "").strip()
            name = (item.get("name") or "").strip()
            category = (item.get("category") or "").strip()
            _logger.debug("Processing group '%s' with category '%s'", name, category)
            if not ext_id and not name:
                stats["skipped"] += 1
                continue

            target_companies = self._resolve_dealer_companies(item)
            if not target_companies:
                target_company_ids = [False]
            else:
                target_company_ids = target_companies.ids

            for company_id in target_company_ids:
                domain = self._build_company_domain(company_id, ext_id=ext_id, name=name)
                group = Group.search(domain, limit=1)
                vals = {}
                if name:
                    vals["name"] = name
                if ext_id:
                    vals["atpm_external_id"] = ext_id
                if category in {"coupon", "warranty"}:
                    vals["category"] = category
                if "active" in item:
                    vals["active"] = bool(item.get("active"))

                component_external_ids = item.get("component_external_ids")
                if component_external_ids is not None:
                    if isinstance(component_external_ids, (set, tuple)):
                        component_external_ids = list(component_external_ids)
                    elif not isinstance(component_external_ids, list):
                        component_external_ids = [component_external_ids]

                    cleaned_external_ids = []
                    for comp_ext in component_external_ids:
                        comp_ext = (comp_ext or "").strip()
                        if comp_ext:
                            cleaned_external_ids.append(comp_ext)

                    target_component_ids = []
                    for comp_ext in cleaned_external_ids:
                        component = Component.search([
                            ("atpm_external_id", "=", comp_ext),
                            ("company_id", "=", company_id),
                        ], limit=1)
                        if component:
                            target_component_ids.append(component.id)
                        else:
                            stats["missing_components"].add(comp_ext)

                    if not component_external_ids:
                        # Explicit request to clear relations
                        vals["component_ids"] = [(6, 0, [])]
                    elif target_component_ids:
                        target_component_ids = list(dict.fromkeys(target_component_ids))
                        vals["component_ids"] = [(6, 0, target_component_ids)]

                vals["company_id"] = company_id or False
                _logger.debug("Item details: %s", json.dumps(item, indent=2))

                if group:
                    group.write(vals)
                    stats["updated"] += 1
                else:
                    if not vals.get("name"):
                        vals["name"] = ext_id or _("Unnamed Warranty Group")
                    Group.create(vals)
                    stats["created"] += 1

        if stats["missing_components"]:
            stats["missing_components"] = sorted(stats["missing_components"])
        else:
            stats.pop("missing_components")

        _logger.info("Warranty group sync stats: %s", stats)
        return stats

    def _upsert_components(self, items):
        Component = request.env["warranty.component"].sudo().with_context(
            allow_atpm_master_sync=True, active_test=False
        )
        Group = request.env["warranty.group"].sudo().with_context(
            allow_atpm_master_sync=True, active_test=False
        )
        stats = {
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "missing_groups": set(),
            "missing_products": [],
        }

        for item in items:
            if not isinstance(item, dict):
                stats["skipped"] += 1
                continue

            ext_id = (item.get("external_id") or "").strip()
            name = (item.get("name") or "").strip()
            if not ext_id and not name:
                stats["skipped"] += 1
                continue

            target_companies = self._resolve_dealer_companies(item)
            if not target_companies:
                target_company_ids = [False]
            else:
                target_company_ids = target_companies.ids

            for company_id in target_company_ids:
                domain = self._build_company_domain(company_id, ext_id=ext_id, name=name)
                component = Component.search(domain, limit=1) if domain else Component.browse()
                vals = {}
                if name:
                    vals["name"] = name
                if ext_id:
                    vals["atpm_external_id"] = ext_id

                category = (item.get("category") or "").strip()
                if category:
                    vals["category"] = category

                duration = item.get("duration_months")
                if duration is not None:
                    try:
                        vals["duration_months"] = max(int(duration), 1)
                    except (TypeError, ValueError):
                        vals["duration_months"] = 1
                odometer = item.get("odometer_km")
                if odometer is not None:
                    try:
                        vals["odometer_km"] = max(int(odometer), 1)
                    except (TypeError, ValueError):
                        vals["odometer_km"] = 1
                if "active" in item:
                    vals["active"] = bool(item.get("active"))

                group_ids = []
                for group_ext in item.get("group_external_ids") or []:
                    group = Group.search([
                        ("atpm_external_id", "=", group_ext),
                        ("company_id", "=", company_id),
                    ], limit=1)
                    if group:
                        group_ids.append(group.id)
                    else:
                        stats["missing_groups"].add(group_ext)
                if group_ids:
                    vals["group_ids"] = [(6, 0, group_ids)]

                line_commands, missing_products = self._prepare_component_lines(
                    item.get("lines"),
                    company_id=company_id,
                )
                if line_commands is not None:
                    vals["line_ids"] = line_commands
                if missing_products:
                    stats["missing_products"].extend(missing_products)

                vals["company_id"] = company_id or False

                if component:
                    component.write(vals)
                    stats["updated"] += 1
                else:
                    # Ensure mandatory defaults
                    if vals.get("duration_months") in (None, 0):
                        vals["duration_months"] = max(int(item.get("duration_months") or 0) or 12, 1)
                    if vals.get("odometer_km") in (None, 0):
                        vals["odometer_km"] = max(int(item.get("odometer_km") or 0) or 1, 1)
                    Component.create(vals)
                    stats["created"] += 1

        if stats["missing_groups"]:
            stats["missing_groups"] = sorted(stats["missing_groups"])
        else:
            stats.pop("missing_groups")

        if stats["missing_products"]:
            stats["missing_products"] = list(dict.fromkeys(stats["missing_products"]))
        else:
            stats.pop("missing_products")

        return stats

    def _upsert_products(self, items):
        Template = request.env["product.template"].sudo()
        Variant = request.env["product.product"].sudo()
        Group = request.env["warranty.group"].sudo().with_context(active_test=False)

        stats = {
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "missing_groups": set(),
            "missing_templates": [],
            "variants": {
                "created": 0,
                "updated": 0,
                "skipped": 0,
            },
        }

        for item in items:
            if not isinstance(item, dict):
                stats["skipped"] += 1
                continue

            target_companies = self._resolve_dealer_companies(item)
            if not target_companies:
                target_company_ids = [False]
            else:
                target_company_ids = target_companies.ids

            for company_id in target_company_ids:
                template = self._find_product_template(Template, item, company_id=company_id)
                if not template:
                    identifier = item.get("external_id") or item.get("atpm_id") or item.get("name")
                    if company_id:
                        identifier = f"{identifier} (company_id={company_id})"
                    stats["missing_templates"].append(identifier or "<unknown>")
                    continue

                vals = self._prepare_product_template_vals(
                    template,
                    item,
                    Group,
                    stats,
                    company_id=company_id,
                )
                if vals:
                    template.with_context(dms_skip_master_sync=True).write(vals)
                    stats["updated"] += 1

                variant_stats = self._sync_product_variants(template, item.get("variants") or [], Variant)
                for key in ("created", "updated", "skipped"):
                    stats["variants"][key] += variant_stats.get(key, 0)

        if stats["missing_groups"]:
            stats["missing_groups"] = sorted(stats["missing_groups"])
        else:
            stats.pop("missing_groups")

        if stats["missing_templates"]:
            stats["missing_templates"] = list(dict.fromkeys(stats["missing_templates"]))
        else:
            stats.pop("missing_templates")

        return stats

    # ------------------------------------------------------------------
    # Product helper methods
    # ------------------------------------------------------------------
    def _find_product_template(self, Template, data, company_id=False):
        company_domain = [("company_id", "=", company_id)]
        fallback_domain = [("company_id", "=", False)]

        def _search_with_company(base_domain):
            template = Template.search(base_domain + company_domain, limit=1)
            if not template and company_id:
                template = Template.search(base_domain + fallback_domain, limit=1)
            return template

        ext_id = (data.get("external_id") or "").strip()
        template = Template.browse()

        ext_id = (data.get("external_id") or "").strip()
        dealer_ids = data.get("dealer_ids") or []
        if isinstance(dealer_ids, (set, tuple)):
            dealer_ids = list(dealer_ids)
        elif not isinstance(dealer_ids, list):
            dealer_ids = [dealer_ids]
        if ext_id:
            ext_candidates = [ext_id]
            if company_id:
                ext_candidates.insert(0, f"{ext_id}::c{company_id}")
            template = _search_with_company([("x_external_id", "in", ext_candidates)])
        if not template:
            atpm_id = self._parse_external_int(data.get("atpm_id"))
            if atpm_id is not None:
                template = _search_with_company([("atpm_id", "=", atpm_id)])
        if not template:
            tmpl_id = self._parse_external_int(data.get("template_id"))
            if tmpl_id:
                template = _search_with_company([("id", "=", tmpl_id)])
        if not template:
            name = (data.get("name") or "").strip()
            if name:
                template = _search_with_company([("name", "=", name)])
        return template

    def _prepare_product_template_vals(self, template, data, Group, stats, company_id=False):
        vals = {}
        company_id = company_id or (template.company_id.id if template.company_id else False)
        name = (data.get("name") or "").strip()
        if name and template.name != name:
            vals["name"] = name

        ext_id = (data.get("external_id") or "").strip()
        if ext_id:
            vals["x_external_id"] = f"{ext_id}::c{company_id}" if company_id else ext_id

        atpm_id = self._parse_external_int(data.get("atpm_id"))
        if atpm_id is not None:
            vals["atpm_id"] = atpm_id

        if "active" in data:
            vals["active"] = bool(data.get("active"))

        if "warranty_available" in data:
            vals["warranty_available"] = bool(data.get("warranty_available"))

        if "purchase_method" in data and "purchase_method" in template._fields:
            vals["purchase_method"] = (data.get("purchase_method") or "").strip() or False

        group_id = False
        group_ext = (data.get("warranty_group_external_id") or "").strip()
        if group_ext:
            group = Group.search([
                "&",
                ("company_id", "=", company_id),
                "|",
                ("atpm_external_id", "=", group_ext),
                ("x_external_id", "=", group_ext),
            ], limit=1)
            if not group:
                parsed_group_id = self._parse_external_int(group_ext)
                if parsed_group_id is not None:
                    group = Group.search([
                        ("company_id", "=", company_id),
                        ("atpm_id", "=", parsed_group_id),
                    ], limit=1)
            if not group and company_id:
                group = Group.search([
                    "&",
                    ("company_id", "=", False),
                    "|",
                    ("atpm_external_id", "=", group_ext),
                    ("x_external_id", "=", group_ext),
                ], limit=1)
            if group:
                group_id = group.id
            else:
                stats["missing_groups"].add(group_ext)

        if not group_id and data.get("warranty_group_id"):
            try:
                candidate = Group.search([
                    ("id", "=", int(data["warranty_group_id"])),
                    ("company_id", "=", company_id),
                ], limit=1)
                if not candidate and company_id:
                    candidate = Group.search([
                        ("id", "=", int(data["warranty_group_id"])),
                        ("company_id", "=", False),
                    ], limit=1)
                if candidate.exists():
                    group_id = candidate.id
            except (TypeError, ValueError):
                pass

        if "warranty_group_external_id" in data or "warranty_group_id" in data:
            vals["warranty_group_id"] = group_id or False

        if not vals:
            _logger.debug("No changes detected for product template %s", template.id)
        return vals

    def _sync_product_variants(self, template, items, Variant):
        stats = {"created": 0, "updated": 0, "skipped": 0}

        for item in items:
            if not isinstance(item, dict):
                stats["skipped"] += 1
                continue

            variant = self._find_product_variant(template, Variant, item)
            if not variant:
                stats["skipped"] += 1
                continue

            vals = self._prepare_product_variant_vals(item, template)
            if not vals:
                stats["skipped"] += 1
                continue

            variant.with_context(dms_skip_master_sync=True).write(vals)
            stats["updated"] += 1

        return stats

    def _find_product_variant(self, template, Variant, data):
        ext_id = (data.get("external_id") or "").strip()
        company_id = template.company_id.id if template.company_id else ""
        variant = Variant.browse()
        if ext_id:
            variant = Variant.search([("x_external_id", "=", f"{ext_id}::c{company_id}")], limit=1)
        if not variant:
            atpm_id = self._parse_external_int(data.get("atpm_id"))
            if atpm_id is not None:
                variant = Variant.search([("atpm_id", "=", atpm_id)], limit=1)
        if not variant:
            default_code = (data.get("default_code") or "").strip()
            if default_code:
                variant = Variant.search([
                    ("default_code", "=", default_code),
                    ("product_tmpl_id", "=", template.id),
                ], limit=1)
        if not variant:
            variant_id = self._parse_external_int(data.get("variant_id"))
            if variant_id:
                variant = Variant.search([("id", "=", variant_id)], limit=1)

        if variant and variant.product_tmpl_id and variant.product_tmpl_id != template:
            variant = variant.filtered(lambda rec: rec.product_tmpl_id == template)

        return variant

    def _prepare_product_variant_vals(self, data, template):
        vals = {}
        ext_id = (data.get("external_id") or "").strip()
        company_id = template.company_id.id if template.company_id else ""
        if ext_id:
            vals["x_external_id"] = f"{ext_id}::c{company_id}"

        atpm_id = self._parse_external_int(data.get("atpm_id"))
        if atpm_id is not None:
            vals["atpm_id"] = atpm_id

        if "default_code" in data:
            vals["default_code"] = (data.get("default_code") or "").strip() or False

        if "barcode" in data:
            vals["barcode"] = (data.get("barcode") or "").strip() or False

        if "active" in data:
            vals["active"] = bool(data.get("active"))

        return vals

    def _prepare_component_lines(self, lines, company_id=False):
        if lines is None:
            return None, []

        Product = request.env["product.product"].sudo()
        missing_products = []
        commands = [(5, 0, 0)]

        for entry in lines:
            if not isinstance(entry, dict):
                continue
            product = self._resolve_product(Product, entry, company_id=company_id)
            if not product:
                descriptor = entry.get("product_external_id") or entry.get("product_default_code") or entry.get("product_name")
                missing_products.append(descriptor or "<unknown>")
                continue
            try:
                qty = float(entry.get("quantity", 1.0)) or 1.0
            except (TypeError, ValueError):
                qty = 1.0
            try:
                price = float(entry.get("price", 0.0)) or 0.0
            except (TypeError, ValueError):
                price = 0.0
            commands.append((0, 0, {
                "product_id": product.id,
                "quantity": qty,
                "price": price,
            }))

        return commands, missing_products

    def _resolve_product(self, Product, data, company_id=False):
        company_domain = [("company_id", "=", company_id)]
        fallback_domain = [("company_id", "=", False)]

        def _search_with_company(base_domain):
            product = Product.search(base_domain + company_domain, limit=1)
            if not product and company_id:
                product = Product.search(base_domain + fallback_domain, limit=1)
            return product

        ext_id = (data.get("product_external_id") or "").strip()
        if ext_id:
            for field_name in ("atpm_id", "x_external_id"):
                field = Product._fields.get(field_name)
                if not field:
                    continue

                value = ext_id
                if field.type in {"integer", "many2one"}:
                    value = self._parse_external_int(ext_id)
                    if value is None:
                        continue

                product = _search_with_company([(field_name, "=", value)])
                if product:
                    return product

        default_code = (data.get("product_default_code") or "").strip()
        if default_code:
            product = _search_with_company([("default_code", "=", default_code)])
            if product:
                return product

        name = (data.get("product_name") or "").strip()
        if name:
            product = _search_with_company([("name", "=", name)])
            if product:
                return product
        return False

    def _parse_external_int(self, ext_id):
        """Return the numeric token from a composite external id like 'prod:foo:42'."""
        if ext_id is None or isinstance(ext_id, bool):
            return None

        if isinstance(ext_id, int):
            return ext_id

        candidate = (str(ext_id) or "").strip()
        if not candidate:
            return None

        if candidate.isdigit():
            return int(candidate)

        for token in reversed(candidate.split(":")):
            token = token.strip()
            if token.isdigit():
                return int(token)

        return None
