from odoo import models, _
from odoo.exceptions import UserError
from odoo.osv import expression

LOCK_STATES = ('waiting', 'confirmed', 'assigned')
INVENTORY_LOCK_STATES = ('confirm', 'wait_for_approval', 'approved')

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _ensure_location_not_locked(self):
        Inventory = self.env['stock.inventory']
        for picking in self:
            if picking.state not in LOCK_STATES:
                continue

            base = [
                ('company_id', '=', picking.company_id.id),
                ('state', 'in', INVENTORY_LOCK_STATES),
            ]

            code = (picking.picking_type_id.code or 'internal')
            if code == 'outgoing':
                if not picking.location_id:
                    continue
                dom = expression.AND([base, [('location_id', '=', picking.location_id.id)]])
            elif code == 'incoming':
                if not picking.location_dest_id:
                    continue
                dom = expression.AND([base, [('location_id', '=', picking.location_dest_id.id)]])
            else:
                src = picking.location_id.id if picking.location_id else None
                dst = picking.location_dest_id.id if picking.location_dest_id else None
                loc_ids = [l for l in {src, dst} if l]
                if not loc_ids:
                    continue
                if len(loc_ids) == 1:
                    loc_dom = [('location_id', '=', loc_ids[0])]
                else:
                    loc_dom = expression.OR([[('location_id', '=', lid)] for lid in loc_ids])
                dom = expression.AND([base, loc_dom])

            inv = Inventory.search(dom, limit=1)
            if inv:
                loc_name = (
                    picking.location_id.display_name if code == 'outgoing'
                    else picking.location_dest_id.display_name if code == 'incoming'
                    else "%s / %s" % (
                        picking.location_id.display_name if picking.location_id else '-',
                        picking.location_dest_id.display_name if picking.location_dest_id else '-',
                    )
                )
                state_label = dict(inv._fields['state'].selection).get(inv.state) or inv.state
                raise UserError(_(
                    "This transfer cannot be processed.\n\n"
                    "A Stock Adjustment '%s' is currently active (status: %s) for location: %s.\n"
                    "Transfers involving this location are locked until the adjustment is validated."
                ) % (inv.name, state_label, loc_name))

    def button_validate(self):
        self._ensure_location_not_locked()
        return super().button_validate()

    def action_confirm(self):
        self._ensure_location_not_locked()
        return super().action_confirm()

    def action_assign(self):
        self._ensure_location_not_locked()
        return super().action_assign()

    def _action_done(self):
        self._ensure_location_not_locked()
        return super()._action_done()
