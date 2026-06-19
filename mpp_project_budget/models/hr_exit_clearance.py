# -*- coding: utf-8 -*-
from odoo import models


class HrWorkflowExitClearance(models.Model):
    _inherit = "hr.workflow.exit.clearance"

    def action_send_paklaring_gd(self):
        return super().action_send_paklaring_gd()
