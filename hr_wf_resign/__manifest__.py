# -*- coding: utf-8 -*-
{
    "name": "HR Workflow – Resign",
    "version": "1.0",
    "category": "Human Resources",
    "author": "Ajie Putra Perdana",
    "depends": ["hr", "mail", "hr_wf_kontrak", "hr_wf_super_admin", "hr_wf_mpd", "employee_duty_roaster"],
    "data": [
        "security/ir.model.access.csv",
        "security/rules.xml",
        "data/resign_sequence.xml",
        "data/resign_cron.xml",
        "views/resign_views.xml",
        "wizard/resign_cancel_wizard_view.xml",
    ],
    "application": False,
    "installable": True,
}
