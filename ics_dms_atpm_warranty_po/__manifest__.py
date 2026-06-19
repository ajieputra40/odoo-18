# -*- coding: utf-8 -*-
{
    'name': "DMS: ATPM Warranty on Purchase Orders",
    'summary': "Adds 'ATPM Warranty' boolean on Purchase Orders; when enabled, all lines are 100% discounted (free).",
    'version': "18.0.1.0.0",
    'category': "Purchases",
    'author': "Gladys",
    'license': "LGPL-3",
    'website': "https://example.com",
    'depends': ["purchase"],
    'data': [
        "security/ir.model.access.csv",
        "views/purchase_order_views.xml"
        ],
    'installable': True,
    'application': False
}
