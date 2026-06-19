{
    'name': 'ICS Approval Matrix Leasing Request',
    'version': '18.0.0.0',
    'category': 'Sales',
    'summary': 'Module for managing leasing requests with approval matrix',
    'description': """
        This module provides functionality to manage leasing requests
        with an integrated approval matrix system. It enhances the sales
        process by ensuring that leasing requests are properly tracked and
        approved according to company policies.
    """,
    'author': 'Mochammad Saleh',
    'website': 'https://www.icscompute.com',
    'depends': ['ics_approval_matrix', 'ics_leasing_request'],
    'data': [
        'data/approving_mail_template_data.xml',
        'data/rejecting_mail_template_data.xml',
        'data/request_approval_mail_template_data.xml',
        'views/leasing_request_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
