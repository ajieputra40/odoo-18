# -*- coding: utf-8 -*-
{
    'name': "Sale Order Approval Matrix",

    'summary': """
        Approval Matrix for Sale Order""",

    'description': """
        Approval Matrix for Sale Order.
    """,

    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'approval',
    'version': '18.0.0.0',
    'depends': ['ics_approval_matrix', 'sale'],
    'data': [
        'data/approving_mail_template_data.xml',
        'data/rejecting_mail_template_data.xml',
        'data/request_approval_mail_template_data.xml',
        'views/sale_order_views.xml',
    ],
    'license': 'AGPL-3',
}
