# -*- coding: utf-8 -*-
{
    "name": "ics_dms_flags_ee",
    "summary": "DMS Integration Flags (ATPM / Odoo Enterprise)",
    "version": "18.0.2.0.6",
    "author": "ICS Compute - Gladys Amanda Junita",
    "license": "LGPL-3",
    "depends": [
        "base",
        "account",
        "product",
        "uom",
        "purchase",
        "ics_atpm_dms_ee",
        "ics_dms_warranty_ee",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/flags_views.xml",
    ],
    "application": False
}
