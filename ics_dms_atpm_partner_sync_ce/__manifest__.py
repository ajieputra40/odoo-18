# -*- coding: utf-8 -*-
{
    "name": "ICS DMS → ATPM | Partner Sync (CE)",
    "summary": "Push Contact from Odoo Community (DMS) to ATPM (Enterprise) via atpm.partner.service",
    "version": "18.0.2.2.1",
    "author": "ICS",
    "license": "LGPL-3",
    "depends": ["base", "contacts", "ics_dms_api_ce","sale_management",'purchase','product','sale_fixed_discount','l10n_id'],
    "data": [
        "views/res_partner_views.xml",
        "views/stock_picking_views.xml",
    ],
    "application": False,
    "installable": True
}
