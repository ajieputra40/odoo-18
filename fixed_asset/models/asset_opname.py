from odoo import models, fields, api

class AssetOpname(models.Model):
    _name = 'asset.opname'
    _description = 'Asset Opname'

    name = fields.Char(
        string='Reference',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('asset.opname') or 'New'
    )

    user_id = fields.Many2one(
        'res.users',
        string='Created By',
        default=lambda self: self.env.user,
        readonly=True
    )

    asset_line_ids = fields.One2many(
        "asset.opname.line",
        "asset_opname_id",
        string="Assets",
        tracking=True,
    )

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('asset.opname') or 'New'
        return super().create(vals)