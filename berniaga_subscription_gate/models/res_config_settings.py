from odoo import fields, models


class BerniagaSubscriptionGateSettings(models.TransientModel):
    _inherit = "res.config.settings"

    master_url = fields.Char(string="Master URL", config_parameter="berniaga.subscription.master_url")
    tenant_db_name = fields.Char(string="Tenant DB Name", config_parameter="berniaga.subscription.tenant_db_name")
    tenant_code = fields.Char(string="Tenant Code", config_parameter="berniaga.subscription.tenant_code")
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
        string="Subscription Status",
        config_parameter="berniaga.subscription.status",
    )
    subscription_end_date = fields.Date(
        string="Subscription End Date",
        config_parameter="berniaga.subscription.end_date",
    )

