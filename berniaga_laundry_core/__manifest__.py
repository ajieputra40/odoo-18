{
    "name": "Berniaga Laundry Core",
    "version": "18.0.1.0.0",
    "category": "Services/Laundry",
    "summary": "Core laundry operations for tenant databases",
    "license": "LGPL-3",
    "depends": ["berniaga_base", "sale", "stock", "purchase", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "data/berniaga_laundry_sequence.xml",
        "data/berniaga_laundry_service_data.xml",
        "views/berniaga_laundry_service_views.xml",
        "views/berniaga_laundry_order_views.xml",
        "views/berniaga_laundry_menus.xml",
    ],
    "application": False,
    "installable": True,
}

