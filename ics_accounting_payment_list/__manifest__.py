{
    'name': 'Payment List',
    'version': '18.0.0.0',
    'category': 'Accounting',
    'summary': 'Shows journal entries that reconcile customer invoices',
    'author': 'PT Innovation Cloud Services',
    'license': 'OEEL-1',
    'depends': ['account'],
    'data': [
        'security/ir.model.access.csv',
        'views/payment_list_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
