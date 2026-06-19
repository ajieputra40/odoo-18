# -*- coding: utf-8 -*-
{
    "name": "ics_warranty_master_sync_ce",
    "summary": "Receive warranty master data from ATPM via API",
    "version": "18.0.1.0.0",
    "author": "ICS Compute",
    "license": "LGPL-3",
    "depends": [
        "ics_warranty_management",
        "ics_atpm_dms_ee_dms",
        "ics_dms_api_ce",
        "ics_dms_atpm_id"
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/warranty_sync_cron.xml",
        "views/warranty_master_views.xml",
        "views/warranty_sync_queue_views.xml",
    ],
    "application": False
}
