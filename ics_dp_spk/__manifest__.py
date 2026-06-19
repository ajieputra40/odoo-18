{
    'name': 'ICS DP SPK',
    'version': '18.0.0.0',
    'summary': 'A module for ICS DP SPK functionality',
    'description': """
        This module provides the necessary functionality for the ICS DP SPK system.
        It includes features such as data processing, system integration, and more.
    """,
    'author': 'Mochammad Saleh',
    'website': 'https://www.icscompute.com',
    'category': 'Sales',
    'license': 'LGPL-3',
    'depends': [
        'ics_dp_request',
        'ics_surat_pesanan_kendaraan'
    ],
    'data': [
        "views/so_downpayment_views.xml",
        "views/sale_order_views.xml"
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
