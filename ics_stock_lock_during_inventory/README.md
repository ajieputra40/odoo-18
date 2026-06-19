# ICS: Lock Transfers During Stock Adjustment (Odoo 18 CE)

Mengunci transfer (`stock.picking`) dengan state `waiting`, `confirmed`, `assigned` bila ada `stock.inventory`
dengan `state = in_progress` dan `location_id` sama dengan `picking.location_id` (Source Location).
Unlock otomatis setelah Stock Adjustment divalidasi.

Hook server-side: `button_validate`, `action_confirm`, `action_assign`, `_action_done`,
wizard `stock.immediate.transfer.process()` & `stock.backorder.confirmation._process()`.
