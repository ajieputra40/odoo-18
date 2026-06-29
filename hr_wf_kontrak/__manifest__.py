# -*- coding: utf-8 -*-
{
    "name": "PMT – HR Kontrak Workflow",
    "summary": "Kontrak workflow with manual & auto trigger, L1/L2/HOD/IR routing, SLA, API queue",
    "version": "18.0.1.0.0",
    "author": "PT Putra Mulia Telecommunication – Ajie",
    "website": "https://example.com",
    "license": "LGPL-3",
    "category": "Human Resources",
    "depends": ["base", "mail", "hr", "hr_wf_super_admin", "employee_duty_roaster", "hr_greatday_connector"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",  
        "data/data.xml",
        "data/mail_template.xml",
        # "data/mail_activity_types.xml",  # optional
        "views/kontrak_views.xml",
        "views/res_config_settings_views.xml",
        "wizard/hr_workflow_kontrak_cancel_wizard.xml",
        "wizard/hr_workflow_kontrak_import_wizard.xml",
    ],
    "assets": {},
    "application": False,
    "installable": True,
    "auto_install": False,
}
