""" Inherit ResCompany Model """
from odoo import fields, models

class ResCompany(models.Model):
    """ Inherit res.company model """
    _inherit = 'res.company'


    spk_sequence = fields.Many2one('ir.sequence', string='SPK Sequence')
    branch_manager_id = fields.Many2one('res.users', string='Kepala Cabang')
    is_parent_company = fields.Boolean(compute="_compute_parent_company")
    leasing_account_id = fields.Many2one('partner.group', string="Leasing Account", store=True)
    vehicle_registration_id = fields.Many2one('partner.group', string="STNK/BPKB", store=True)

    def _compute_parent_company(self):
        for record in self:
            if record.parent_id:
                record.is_parent_company = True
            else:
                record.is_parent_company = False