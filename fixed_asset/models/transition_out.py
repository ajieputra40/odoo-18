from odoo import models, fields, api

class TransitionOut(models.Model):
    _name = 'transition.out'
    _description = 'Transition Out'

    name = fields.Char(
        string='Reference',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('transition.out') or 'New'
    )

    user_id = fields.Many2one(
        'res.users',
        string='Created By',
        default=lambda self: self.env.user,
        readonly=True
    )

    asset_line_ids = fields.One2many(
        "transition.out.line",
        "transition_out_id",
        string="Assets",
        tracking=True,
    )

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('transition.out') or 'New'
        return super().create(vals)