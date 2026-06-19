from odoo import fields, http
from odoo.http import request


class BerniagaTenantWebsite(http.Controller):
    @http.route("/trial", type="http", auth="public", website=True, methods=["GET", "POST"], csrf=True)
    def trial_form(self, **post):
        if request.httprequest.method == "POST":
            vals = {
                "name": post.get("name"),
                "owner_name": post.get("owner_name"),
                "phone": post.get("phone"),
                "email": post.get("email"),
                "city": post.get("city"),
                "outlet_count": int(post.get("outlet_count") or 1),
                "subscription_status": "lead",
                "request_source": "website_trial",
            }
            tenant = request.env["berniaga.tenant"].sudo().create(vals)
            tenant.message_post(body="Trial request submitted from website form.")
            return request.redirect("/trial/thanks")
        return request.render("berniaga_tenant_management.trial_form_page", {})

    @http.route("/trial/thanks", type="http", auth="public", website=True)
    def trial_thanks(self, **kw):
        return request.render("berniaga_tenant_management.trial_thanks_page", {})

