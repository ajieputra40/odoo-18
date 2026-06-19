# -*- coding: utf-8 -*-
{
    "name": "ICS: Lock Transfers During Stock Adjustment",
    "summary": "Blokir transfer saat ada Stock Adjustment IN PROGRESS pada Source Location yang sama.",
    "version": "18.0.1.0.0",
    "author": "ICS Compute - Gladys.Junita@icscompute.com",
    "license": "LGPL-3",
    "category": "Inventory/Inventory",
    "depends": [
        "stock",
        "inventory_stock_adjustments",
    ],
    "data": [
        "security/ir.model.access.csv",
    ],
    "installable": True,
    "application": False,
}
