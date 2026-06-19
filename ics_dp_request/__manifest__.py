{
    'name': 'ICS DP Request',
    'version': '18.0.0.0',
    'summary': 'Module for handling down payment requests',
    'description': """
        This module provides functionalities to handle and process
        down payment request.
    """,
    'author': 'Mochammad Saleh',
    'website': 'http://www.icscompute.com',
    'category': 'Sales',
    'depends': [
        'base',
        'sale',
        'sale_management',
        'account',
        'base_accounting_kit'
    ],
    'data': [
        'data/ir_sequence.xml',
        'security/res_groups.xml',
        'security/ir_rules.xml',
        'security/ir.model.access.csv',
        'views/res_config_settings_views.xml',
        'views/so_downpayment_views.xml',
        'views/sale_order_views.xml',
        'views/account_payment_views.xml',
        'views/account_move_views.xml',
        'views/so_downpayment_action.xml',
        'wizard/dp_payment_register_views.xml',
        'wizard/dp_reconcile_wizard_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
