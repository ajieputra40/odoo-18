{
    "name": "Berniaga Laundry POS",
    "version": "18.0.1.0.0",
    "category": "Services/Laundry",
    "summary": "POS integration for Berniaga Laundry tenant databases",
    "license": "LGPL-3",
    "depends": ["berniaga_laundry_core", "point_of_sale"],
    "data": [
        "security/ir.model.access.csv",
        "data/berniaga_pos_payment_note_data.xml",
        "views/berniaga_pos_payment_note_views.xml",
        "views/pos_order_views.xml",
    ],
    "application": False,
    "installable": True,
}

