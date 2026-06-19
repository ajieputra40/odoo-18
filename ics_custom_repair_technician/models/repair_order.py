from odoo import models, fields, _
from odoo.exceptions import UserError

class RepairOrder(models.Model):
    _inherit = "repair.order"

    technician_ids = fields.Many2many(
        "hr.employee",
        string="Technicians"
    )

    def _check_technician_required(self):
        for rec in self:
            if not rec.technician_ids:
                raise UserError(_("Please assign at least one Technician before confirming the repair."))

    def action_validate(self):
        self._check_technician_required()
        return super().action_validate()
