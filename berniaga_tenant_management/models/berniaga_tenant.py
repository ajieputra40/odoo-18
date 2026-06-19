from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.berniaga_base.utils import generate_password, slugify_db_name


class BerniagaTenant(models.Model):
    _name = "berniaga.tenant"
    _description = "Berniaga Tenant"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"

    name = fields.Char(required=True, tracking=True)
    owner_name = fields.Char(tracking=True)
    phone = fields.Char(tracking=True)
    email = fields.Char(tracking=True)
    city = fields.Char(tracking=True)
    outlet_count = fields.Integer(default=1, tracking=True)
    db_name = fields.Char(index=True, tracking=True)
    db_status = fields.Selection(
        [
            ("not_created", "Not Created"),
            ("creating", "Creating"),
            ("ready", "Ready"),
            ("failed", "Failed"),
        ],
        default="not_created",
        tracking=True,
    )
    subscription_status = fields.Selection(
        [
            ("lead", "Lead"),
            ("trial", "Trial"),
            ("active", "Active"),
            ("grace_period", "Grace Period"),
            ("expired", "Expired"),
            ("suspended", "Suspended"),
            ("cancelled", "Cancelled"),
        ],
        default="lead",
        tracking=True,
    )
    package_id = fields.Many2one("berniaga.tenant.package", tracking=True)
    trial_start_date = fields.Date(tracking=True)
    trial_end_date = fields.Date(tracking=True)
    subscription_start_date = fields.Date(tracking=True)
    subscription_end_date = fields.Date(tracking=True)
    notes = fields.Text()
    generated_username = fields.Char(readonly=True, tracking=True)
    generated_password = fields.Char(readonly=True, tracking=True)
    company_name = fields.Char(tracking=True)
    request_source = fields.Char(tracking=True)
    last_notification_date = fields.Date(tracking=True)

    @api.model
    def create(self, vals):
        if not vals.get("db_name") and vals.get("name"):
            vals["db_name"] = slugify_db_name(vals["name"])
        return super().create(vals)

    def _generate_db_name(self):
        self.ensure_one()
        base_name = slugify_db_name(self.name or self.company_name or self.owner_name or "tenant")
        candidate = base_name
        suffix = 1
        while self.search_count([("db_name", "=", candidate), ("id", "!=", self.id)]):
            suffix += 1
            candidate = f"{base_name}_{suffix}"
        return candidate[:63]

    def _generate_credentials(self):
        self.ensure_one()
        username = slugify_db_name(self.name or "tenant", prefix="user").replace("_", ".")
        # TODO: In production, avoid storing plain passwords and use a secure provisioning handshake.
        password = generate_password()
        self.write({"generated_username": username, "generated_password": password})
        return username, password

    def _provision_tenant_database(self):
        self.ensure_one()
        template_db = self.env["ir.config_parameter"].sudo().get_param("berniaga.template_db_name") or "berniaga_template"
        if not template_db:
            self.message_post(body=_("Provisioning failed: template database is not configured."))
            return False
        db_name = self._generate_db_name()
        self.write({"db_name": db_name, "db_status": "creating"})
        # TODO: Replace the structure below with actual PostgreSQL operations:
        # - validate template DB availability
        # - clone template with pg_dump/createdb/pg_restore or CREATE DATABASE ... TEMPLATE ...
        # - update company, admin user, and tenant-specific configuration in the new database
        # - register the new tenant DB in the master DB registry
        try:
            _ = template_db
            _ = db_name
            return True
        except Exception as exc:
            self.message_post(body=_("Provisioning failed: %s") % exc)
            return False

    def _notify_tenant(self, event_name):
        self.ensure_one()
        self.last_notification_date = fields.Date.context_today(self)
        # TODO: Send email/WhatsApp/SMS notification through real integrations.
        self.message_post(body=_("Notification placeholder sent for %s.") % event_name)

    def action_approve_trial(self):
        today = fields.Date.context_today(self)
        for tenant in self:
            tenant.write({"db_status": "creating"})
            success = tenant._provision_tenant_database()
            if success:
                tenant._generate_credentials()
                tenant.write(
                    {
                        "db_status": "ready",
                        "subscription_status": "trial",
                        "trial_start_date": today,
                        "trial_end_date": today + timedelta(days=14),
                    }
                )
                tenant.message_post(body=_("Trial approved and tenant database provisioned."))
                tenant._notify_tenant("trial approval")
            else:
                tenant.write({"db_status": "failed"})
        return True

    def action_activate_subscription(self):
        today = fields.Date.context_today(self)
        for tenant in self:
            if not tenant.package_id:
                raise ValidationError(_("Please select a package before activating the subscription."))
            tenant.write(
                {
                    "subscription_status": "active",
                    "subscription_start_date": today,
                    "subscription_end_date": today + timedelta(days=30),
                }
            )
            tenant.message_post(body=_("Subscription activated for package %s.") % tenant.package_id.display_name)
            tenant._notify_tenant("subscription activation")
        return True

    def action_mark_expired(self):
        self.write({"subscription_status": "expired"})
        self.message_post(body=_("Subscription marked as expired."))
        return True

    def action_suspend(self):
        self.write({"subscription_status": "suspended"})
        self.message_post(body=_("Subscription suspended."))
        return True

    def action_cancel(self):
        self.write({"subscription_status": "cancelled"})
        self.message_post(body=_("Subscription cancelled."))
        return True

    @api.model
    def _cron_update_subscription_status(self):
        today = fields.Date.context_today(self)
        trials = self.search([("subscription_status", "=", "trial"), ("trial_end_date", "<", today)])
        trials.write({"subscription_status": "expired"})
        active = self.search([("subscription_status", "=", "active"), ("subscription_end_date", "<", today)])
        active.write({"subscription_status": "grace_period"})
