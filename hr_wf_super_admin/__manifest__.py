# -*- coding: utf-8 -*-
{
    "name": "Workflow Super Admin",
    "version": "1.0",
    "summary": "Universal Super Admin access for all HR Workflows",
    "author": "Ajie Putra Perdana - PMT",
    "depends": [
        "base",
        "mail",
    ],
    "data": [
        "security/hr_wf_super_admin.xml",
        "security/ir.model.access.csv",
    ],
    "installable": True,
    "application": False,
}