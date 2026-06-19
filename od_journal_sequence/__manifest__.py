# -*- coding: utf-8 -*-

{
    'name': 'Journal Sequence For Odoo 18',
    'version': '18.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Odoo Journal Sequence, Journal Entry Sequence, Odoo 18 Journal Sequence, Journal Sequence For Odoo 18, Journal Sequence For Invoice',
    'description': 'Odoo Journal Sequence, Journal Entry Sequence, Odoo 18 Journal Sequence, Journal Sequence For Odoo 18, Journal Sequence For Invoice',
    'sequence': '1',
    'author': 'Gladys Amanda Junita - ICS Compute',
    'support': 'gladys.junita@icscompute.com',
    'live_test_url': 'https://www.youtube.com/watch?v=z-xZwCah7wM',
    'depends': ['account'],
    'demo': [],
    'data': [
        'security/ir.model.access.csv',
        'views/account_journal.xml',
        'views/account_move.xml',
    ],
    'license': 'OPL-1',

    'installable': True,
    'application': False,

}
