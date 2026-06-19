# -*- coding: utf-8 -*-
{
    "name": "ics_dms_orders_ee",
    "summary": "DMS Integration — Orders (5.11.1–5.11.2)",
    "version": "18.0.2.1.0",
    "author": "ICS Compute – Gladys Amanda Junita",
    "website": "https://icscompute.com",
    "license": "LGPL-3",
    "depends": ["base", "product", "uom", "contacts", "account", "stock", "ics_atpm_dms_ee"],
    "data": [
        "security/ir.model.access.csv",
        "views/dms_order_views.xml",
        "views/res_partner_views.xml"
    ],
    "application": False
}
