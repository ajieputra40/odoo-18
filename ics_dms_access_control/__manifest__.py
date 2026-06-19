# -*- coding: utf-8 -*-
{
    "name": "ICS DMS Access Control",
    "version": "18.0.1.0.0",
    "category": "Administration",
    "summary": "Adds DMS Integration Role (Administrator/User) and menu-based access control",
    "author": "ICS Compute – Gladys Amanda Junita",
    "depends": ["base"],
    "data": [
        "security/dms_groups.xml",
        "views/res_users_views.xml",
        # "views/dms_menu_access.xml",
    ],
    "application": False,
    "installable": True,
    "license": "LGPL-3",
}