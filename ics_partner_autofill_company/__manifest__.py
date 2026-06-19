# -*- coding: utf-8 -*-
{
    "name": "ICS Partner Autofill Company",
    "summary": "Autofill company on Contacts from active companies; enforce Allowed Companies; read-only.",
    "version": "18.0.1.0.0",
    "author": "Gladys Amanda Junita <gladys.junita@icscompute.com>",
    "website": "https://icscompute.com",
    "category": "Contacts",
    "license": "LGPL-3",
    "depends": ["base", "contacts"],
    "data": [
        "security/partner_company_rules.xml",
        "views/res_partner_views.xml",
    ],
    "installable": True,
    "application": False,
}
