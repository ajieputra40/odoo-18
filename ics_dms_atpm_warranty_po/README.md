
# DMS: ATPM Warranty on Purchase Orders (Odoo 18)

Adds a boolean **ATPM Warranty** on Purchase Orders. When checked, all lines are automatically set to **100% Discount**, making the order free.

## Installation
1. Copy the folder `ics_dms_atpm_warranty_po` into your Odoo 18 addons path.
2. Update Apps List, then install the module "DMS: ATPM Warranty on Purchase Orders".

## Notes
- The module relies on Odoo's standard `discount` field on `purchase.order.line`.
- Works via UI (onchange), imports, and RPC (create/write) hardening.
