{
    'name': 'ICS Leasing Request',
    'version': '18.0.0.0',
    'summary': 'Module for managing leasing requests',
    'description': """
        This module provides functionalities to manage leasing requests within the system.
        It includes features for creating, tracking, and processing leasing requests.
    """,
    'author': 'Mochammad Saleh',
    'website': 'http://www.icscompute.com',
    'category': 'Accounting',
    'depends': [
        'base',
        'account',
        'product',
        'ics_approval_matrix_sale',
        'ics_partner_group',
        'sales_team'
    ],
    'data': [
        "data/ir_sequence_data.xml",
        "security/res_groups.xml",
        "security/ir_rules.xml",
        "security/ir.model.access.csv",
        "views/res_config_settings_views.xml",
        "views/leasing_request_views.xml",
        "views/sale_order_views.xml",
        "views/account_move_views.xml"
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
