{
    "name": "Continental Power E-OPEX",
    "summary": "Electronic OPEX request, transfer, and expense settlement",
    "version": "18.0.1.0.0",
    "license": "LGPL-3",
    "category": "Accounting",
    "depends": ["base", "mail", "hr"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",
        "data/ir_sequence.xml",
        "views/opex_master_views.xml",
        "views/opex_request_views.xml",
        "views/opex_menu.xml",
    ],
    "installable": True,
}
