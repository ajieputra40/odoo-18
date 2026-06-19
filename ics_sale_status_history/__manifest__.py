{
    'name': 'ICS Sale Status History',
    'version': '18.0.0.0',
    'summary': 'Customize and track quotation status changes on Sale Orders',
    'description': 'This module adds a new field to track the history of quotation status changes on Sale Orders.',
    'category': 'Sales',
    'author': 'Mochammad Saleh',
    'website': "http://www.icscompute.com",
    'license': 'LGPL-3',
    'depends': [
        'sale',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
