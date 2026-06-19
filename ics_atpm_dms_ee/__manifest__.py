# -*- coding: utf-8 -*-
{
    "name": "ATPM–DMS Integration (EE) – Dual API Keys",
    "summary": "Two-way integration via Base URL + Outbound/Inbound API Keys. Settings app/block (Odoo 18 EE).",
    "version": "18.0.2.0.1",
    "author": "ICS Compute – Gladys Amanda Junita",
    "website": "https://icscompute.com",
    "license": "LGPL-3",
    "depends": ["base", "contacts", "product", "uom", "mail", "base_setup", "sale_management"],
    "data": [
        "security/ir.model.access.csv",
        "views/menus.xml",
        "views/res_config_settings_views.xml",
        "views/dms_settings_views.xml",
        "views/res_partner_views.xml",
        "views/sale_order_views.xml",
    ],
    "application": True,
    "installable": True
}
