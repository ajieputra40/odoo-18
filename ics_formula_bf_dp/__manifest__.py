# -*- coding: utf-8 -*-
{
    "name": "ICS Leasing: DP Auto-Fill & Leasing Amount",
    "summary": "Auto-isi DP dari so.downpayment dan hitung Leasing Amount = Unit Price - DP",
    "version": "18.0.1.0.0",
    "author": "Gladys Amanda Junita <Gladys.Junita@icscompute.com>, Mochammad Saleh <mochammad.saleh@icscompute.com>",
    "website": "https://icscompute.com",
    "license": "LGPL-3",
    "depends": [
        'base',
        'ics_leasing_request',
        'ics_dp_request'
    ],
    "data": [
        "views/leasing_request_view.xml",
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
