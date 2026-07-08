{
    "name": "E-OPEX Dashboard",
    "summary": "Dashboard khusus untuk monitoring E-OPEX",
    "version": "18.0.1.0.0",
    "license": "LGPL-3",
    "category": "Accounting",
    "depends": ["base", "hr", "web", "aventis_e_opex"],
    "data": [
        "views/eopex_dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "eopex_dashboard/static/src/dashboard/eopex_dashboard.css",
            "eopex_dashboard/static/src/dashboard/eopex_dashboard.js",
            "eopex_dashboard/static/src/dashboard/eopex_dashboard.xml",
        ],
    },
    "installable": True,
}
