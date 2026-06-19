# -*- coding: utf-8 -*-
{
    'name': 'Warranty/SPK Bridge',
    'summary': 'Align SPK order types with warranty repair workflows',
    'version': '18.0.1.0',
    'category': 'Sales/Repair',
    'author': 'mochammad.saleh@icscompute.com',
    'website': 'https://www.icscompute.com',
    'license': 'OPL-1',
    'depends': [
        'ics_warranty_management',
        'ics_surat_pesanan_kendaraan',
    ],
    'data': [
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': False,
}
