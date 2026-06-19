from odoo import fields, models


class HrRecruitmentStage(models.Model):
    _inherit = "hr.recruitment.stage"

    commitment_letter = fields.Binary("Commitment Letter")
    commitment_letter_filename = fields.Char("Commitment Letter Filename")
    sign_field = fields.Binary("Sign")
    sign_field_filename = fields.Char("Sign Filename")
