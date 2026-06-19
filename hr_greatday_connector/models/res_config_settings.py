from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    gdh_env = fields.Selection([
        ("dev", "Development"),
        ("prod", "Production"),
    ], default="dev", string="Environment", config_parameter="gdh.env")

    gdh_dev_url = fields.Char(
        string="Dev API URL",
        default="https://dev.greatdayhr.com/",
        config_parameter="gdh.dev.url"
    )
    gdh_prod_url = fields.Char(
        string="Prod API URL",
        default="https://greatdayhr.com/",
        config_parameter="gdh.prod.url"
    )

    gdh_access_key = fields.Char(string="Access Key", config_parameter="gdh.access.key")
    gdh_access_secret = fields.Char(string="Access Secret", config_parameter="gdh.access.secret")

    gdh_cached_token = fields.Char(string="Last Token", config_parameter="gdh.token")