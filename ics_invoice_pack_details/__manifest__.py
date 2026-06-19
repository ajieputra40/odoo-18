# -*- coding: utf-8 -*-
{
    "name": "ICS Invoice Pack Details",
    "version": "18.0.1.0.0",
    "summary": "Show Product Pack Details on Customer Invoices when SO has pack",
    "author": "Gladys Amanda Junita - Gladys.Junita@icscompute.com",
    "license": "LGPL-3",
    "depends": [
        "account",
        "sale_management",
        "product",
        "product_combo_pack",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/account_move_views.xml",
    ],
    "installable": True,
    "application": False,
}
