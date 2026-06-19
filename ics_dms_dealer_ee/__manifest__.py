# -*- coding: utf-8 -*-
{
    "name": "ics_dms_dealer_ee",
    "summary": "DMS Integration — Dealer Company (5.4.1–5.4.4)",
    "version": "18.0.2.1.0",
    "author": "ICS Compute – Gladys Amanda Junita",
    "website": "https://icscompute.com",
    "license": "LGPL-3",
    "depends": ["base", "contacts", "account", "product", "ics_atpm_dms_ee"],
    "data": [
        "views/dealer_company_views.xml",
        "security/ir.model.access.csv",
        "views/dms_dealer_views.xml",
        "views/dms_dealer_menu.xml",
    ],
    "application": False
}
