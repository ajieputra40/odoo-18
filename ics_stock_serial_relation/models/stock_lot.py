# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockProductionLot(models.Model):
    _inherit = "stock.lot"

    # Child → Parent (single parent)
    parent_serial_id = fields.Many2one(
        "stock.lot",
        string="Parent Serial Number",
        help="Parent serial number that groups related child serial numbers.",
        index=True,
        ondelete="restrict",
        domain="[('id', '!=', id)]",   # cannot choose itself
        copy=False,
    )

    # Parent → Children (auto-computed by inverse of Many2one)
    child_serial_ids = fields.One2many(
        "stock.lot",
        "parent_serial_id",            # <-- inverse_name
        string="Child Serial Numbers",
        help="Serial numbers that reference this lot as their parent.",
        copy=False,
    )

    @api.constrains("parent_serial_id")
    def _check_parent_serial_id(self):
        """No self-parenting and no cycles (A→B→C→A)."""
        for lot in self:
            parent = lot.parent_serial_id
            seen = set()
            while parent:
                if parent.id == lot.id:
                    raise ValidationError(
                        _("A serial number cannot reference itself (directly or indirectly) as its parent.")
                    )
                if parent.id in seen:  # (extra safety)
                    raise ValidationError(_("Cyclic parent-child relationship is not allowed."))
                seen.add(parent.id)
                parent = parent.parent_serial_id
