{
    "name": "Aventis E-OPEX",
    "summary": "Electronic OPEX request and settlement workflow for Aventis field team",
    "version": "18.0.1.0.0",
    "license": "LGPL-3",
    "category": "Accounting",
    "depends": ["base", "mail", "hr", "web", "ica_web_responsive", "vehicle_master_data", "eopex_dashboard"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",
        "data/ir_sequence.xml",
        "views/hr_employee_views.xml",
        "views/opex_master_views.xml",
        "views/opex_request_views.xml",
        "views/opex_menu.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "aventis_e_opex/static/src/webclient/menu_badge.js",
            "aventis_e_opex/static/src/webclient/menu_badge.xml",
            "aventis_e_opex/static/src/webclient/geolocation_capture_action.js",
        ],
    },
    "installable": True,
}
