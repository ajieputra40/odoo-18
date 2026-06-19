# -*- coding: utf-8 -*-
{
    "name": "DMS ATPM ID",
    "version": "18.0.1.3.0",
    "category": "Integration",
    "summary": "Adds ATPM ID field to synced models for DMS",
    "author": "ICS Compute",
    "website": "https://www.icscompute.com",
    "license": "LGPL-3",
    'depends': ['base', 'account', 'product', 'uom'],
    "data": [
        "views/atpm_views.xml",
    ],
    "installable": True,
    "application": False,
}