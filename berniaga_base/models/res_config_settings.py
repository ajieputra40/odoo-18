from odoo import fields, models


class BerniagaResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    berniaga_template_db_name = fields.Char(
        string="Berniaga Template DB",
        config_parameter="berniaga.template_db_name",
    )
    berniaga_master_db_name = fields.Char(
        string="Berniaga Master DB",
        config_parameter="berniaga.master_db_name",
    )

