# -*- coding: utf-8 -*-
{
    "name": "ICS Sale Internal Approval",
    "version": "18.0.1.0.2",
    "summary": "Adds Internal Approved state on SO; auto-sync from Leasing Requests",
    "author": "Gladys Amanda Junita - Gladys.Junita@icscompute.com, mochammad.saleh@icscompute.com",
    "license": "LGPL-3",
    "depends": [
        "base",
        "sale_management",
        "account",
        "mail",
        "product",
        'ics_approval_matrix_sale',
        "ics_leasing_request",
        "ics_surat_pesanan_kendaraan"
    ],
    "data": [
        "views/sale_order_views.xml",
        "views/leasing_request_views_inherit.xml",
        "views/leasing_request_action.xml"
    ],
    "installable": True,
    "application": False,
}
