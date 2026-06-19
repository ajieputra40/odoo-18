{
    "name": "ICS Sale Pack Details",
    "version": "18.0.1.0.0",
    "summary": "Show Product Pack components on Sales Order",
    "author": "Gladys Amanda Junita - Gladys.Junita@icscompute.com",
    "license": "LGPL-3",
    "depends": ["sale_management","sale_stock", "product", "stock","account", "product_combo_pack"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
        "views/product_template_views.xml",
    ],
    "installable": True,
    "application": False,
}
