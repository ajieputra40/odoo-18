{
    "name": "PM Maintenance - Jakpro",
    "summary": "Preventive Maintenance workflow with dual reports for Jakpro (Jakarta Infrastruktur)",
    "version": "18.0.1.0.0",
    "author": "Your Company",
    "website": "https://example.com",
    "category": "Operations/Maintenance",
    "license": "LGPL-3",
    "depends": ["base", "mail", "web", "project",],
    "data": [
        "security/ir.model.access.csv",
        "data/sequence.xml",
        "data/partner_data.xml",
        "views/menu.xml",
        "views/pm_site_views.xml",
        "views/pm_type_views.xml",
        "views/pm_operator_views.xml",
        "views/pm_task_views.xml",
        "views/pm_lampiran_views.xml",
        "reports/report_actions.xml",
        "reports/report_pm_site_maintenance.xml",
        "reports/report_pm_lampiran_telkom.xml",
        "reports/report_paperformat.xml"
    ],
    "assets": {
        "web.assets_backend": [
            # place for JS/CSS if needed later
        ]
    },
    "application": True,
    "installable": True,
}
