from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class BerniagaLaundryPortal(CustomerPortal):
    def _find_public_order(self, code, phone):
        domain = ["|", ("tracking_code", "=", code), ("name", "=", code)]
        order = request.env["berniaga.laundry.order"].sudo().search(domain, limit=1)
        if not order:
            return request.env["berniaga.laundry.order"]
        if (order.phone or "").strip() != (phone or "").strip():
            return request.env["berniaga.laundry.order"]
        return order

    @http.route("/track", type="http", auth="public", website=True, methods=["GET", "POST"], csrf=True)
    def track(self, **post):
        values = {}
        if request.httprequest.method == "POST":
            order = self._find_public_order(post.get("code"), post.get("phone"))
            if order:
                return request.redirect(f"/track/result?code={post.get('code')}&phone={post.get('phone')}")
            values["error"] = "Order not found or phone number does not match."
        return request.render("berniaga_laundry_portal.track_page", values)

    @http.route("/track/result", type="http", auth="public", website=True)
    def track_result(self, code=None, phone=None, **kw):
        order = self._find_public_order(code, phone)
        return request.render(
            "berniaga_laundry_portal.track_result_page",
            {
                "order": order if order else None,
                "code": code,
                "phone": phone,
            },
        )

    @http.route("/my/laundry-orders", type="http", auth="user", website=True)
    def portal_my_laundry_orders(self, **kw):
        partner = request.env.user.partner_id
        orders = request.env["berniaga.laundry.order"].sudo().search([("partner_id", "=", partner.id)])
        return request.render("berniaga_laundry_portal.portal_my_laundry_orders", {"orders": orders})

