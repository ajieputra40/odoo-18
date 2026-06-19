{
    'name': 'Cash Rounding Method Automatic Defaults',
    'version': '18.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Default cash rounding method on sales orders and invoices',
    'depends': [
        'account',
        'sale',
        'ics_surat_pesanan_kendaraan',
    ],
    'data': [
        'views/res_company_views.xml',
        'views/sale_order_views.xml',
    ],
    'license': 'LGPL-3',
    'application': False,
    'installable': True,
    'post_init_hook': 'post_init_hook',
}
