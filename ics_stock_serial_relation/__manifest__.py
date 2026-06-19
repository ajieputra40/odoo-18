{
    'name': 'ICS Stock Serial Relation',
    'version': '18.0.1.0.0',
    'summary': 'Manage parent-child links between stock serial numbers and surface them on helpdesk tickets.',
    'category': 'Inventory',
    'author': 'mochammad.saleh@icscompute.com',
    'website': 'https://www.icscompute.com',
    'license': 'LGPL-3',
    'depends': [
        'ics_surat_pesanan_kendaraan',
        'ics_helpdesk_repair_community'
    ],
    'data': [
        'views/stock_lot_views.xml',
        'views/ticket_helpdesk_views.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}

