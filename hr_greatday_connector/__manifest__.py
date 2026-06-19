{
    "name": "HR GreatDay Connector",
    "version": "1.0",
    "category": "Human Resources",
    "depends": ["base", "hr", "mail"],
    "author": "Ajie Putra Perdana",
    "description": "GreatDayHR API Integration for HR Workflows",
    "data": [
        "security/ir.model.access.csv",
        "views/res_config_settings_view.xml",
        "views/greatday_dashboard.xml",
        "views/greatday_log_views.xml",
        "views/greatday_letter_views.xml",
    ],
    "installable": True,
    "application": False,
}