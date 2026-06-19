# -*- coding: utf-8 -*-
{
    "name": "ICS Repair Pack Details",
    "version": "18.0.1.0.0",
    "summary": "Show components when product to repair is a Pack",
    "author": "Gladys Amanda Junita - Gladys.Junita@icscompute.com",
    "license": "LGPL-3",
    "depends": [
        "repair",
        "product",
        "product_combo_pack", 
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/repair_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
