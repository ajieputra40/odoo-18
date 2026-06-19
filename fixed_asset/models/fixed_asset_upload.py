from odoo import models, fields, api

class FixedAssetUpload(models.Model):
    _name = 'fixed.asset.upload'
    _description = 'Fixed Asset Upload Batch'

    name = fields.Char(string='Reference', required=True, default=lambda self: self.env['ir.sequence'].next_by_code('fixed.asset.upload'))
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user, readonly=True)
    asset_line_ids = fields.One2many('fixed.asset.upload.line', 'upload_id', string='Assets')
