{
    'name': 'ICS Approval Matrix DP Request',
    'version': '18.0.0.0',
    'category': 'Sales',
    'summary': 'Module for managing down payment requests with approval matrix',
    'description': """
        This module provides functionality to manage down payment requests
        with an integrated approval matrix system. It enhances the sales
        process by ensuring that down payments are properly tracked and
        approved according to company policies.
    """,
    'author': 'Mochammad Saleh',
    'website': 'https://www.icscompute.com',
    'depends': ['ics_approval_matrix', 'ics_dp_request'],
    'data': [
        'data/approving_mail_template_data.xml',
        'data/rejecting_mail_template_data.xml',
        'data/request_approval_mail_template_data.xml',
        'views/so_downpayment_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
