# -*- coding: utf-8 -*-
{
    'name': "Payment Approval Matrix",

    'summary': """
        Approval Matrix for Payment""",

    'description': """
        Approval Matrix for Payment.
    """,

    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'approval',
    'version': '18.0.1.0',
    'depends': ['ics_approval_matrix', 'account'],
    'data': [
        'data/approving_mail_template_data.xml',
        'data/rejecting_mail_template_data.xml',
        'data/ir_actions_server_data.xml',
        'data/request_approval_mail_template_data.xml',
        'views/account_payment_views.xml',
        'views/account_move_views.xml',
    ],
    'license': 'AGPL-3',
}
