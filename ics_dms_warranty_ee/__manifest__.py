# -*- coding: utf-8 -*-
{
    "name": "ics_dms_warranty_ee",
    "summary": "DMS Integration — Warranty (view-only, created/updated by DMS)",
    "version": "18.0.1.4.0",
    "author": "ICS Compute - Gladys Amanda Junita",
    "website": "",
    "license": "LGPL-3",
    "depends": [
        "base",
        "contacts",
        "product",
        "uom",
        "mail",
        'ics_atpm_dms_ee'
    ],
    "data": [
        "security/res_groups.xml",
        "security/ir.model.access.csv",
        "views/dms_warranty_claim_views.xml",
        "views/dms_warranty_views.xml",
        "views/product_views.xml",
        "views/warranty_component_views.xml",
        "views/warranty_group_views.xml",
        "views/menu.xml",
    ],
    "application": False
}
