# -*- coding: utf-8 -*-

from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    state_change_history_ids = fields.One2many(
        'sale.order.state.change.history',
        'sale_order_id',
        string='State Change History'
    )

    def _get_state_label(self, state_value):
        """Return the label for the given state value."""
        state_field = self._fields['state']
        selection = dict(state_field.selection)
        return selection.get(state_value, state_value)

    def write(self, vals):
        # 1) remember the old states so we can compare after the write
        old_states = {o.id: o.state for o in self} if 'state' in vals else {}
        res = super().write(vals)
        # 2) only if state was in the incoming vals and actually changed
        if 'state' in vals:
            history = self.env['sale.order.state.change.history']
            for order in self:
                if old_states.get(order.id) != order.state:
                    history.create({
                        'sale_order_id': order.id,
                        'quotation_status': order._get_state_label(order.state),
                        'change_by':    self.env.uid,
                    })
        return res

    @api.model_create_multi
    def create(self, vals_list):
        # if you also want to log the very first state, you can
        orders = super().create(vals_list)
        history = self.env['sale.order.state.change.history']
        for order in orders:
            history.create({
                'sale_order_id': order.id,
                'quotation_status': order._get_state_label(order.state),
                'change_by': order.create_uid.id,
            })
        return orders