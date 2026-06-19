{
    "name": "SOP Hub",
    "version": "18.0.1.0.0",
    "summary": "SOP/document repository with filters & acknowledgements",
    "license": "LGPL-3",
    "author": "Your Company",
    "depends": ["base", "mail", "hr"],
    "data": [
        "security/sop_security.xml",
        "security/ir.model.access.csv",
        "views/sop_document_views.xml",
        "views/sop_ack_views.xml",
        "views/sop_type_views.xml",
        "views/sop_item_views.xml",
        "views/sop_menu.xml",   # <-- actions + menus terakhir
    ],
    "application": True,
}