# -*- coding: utf-8 -*-
{
    'name': "Partner Group",
    'summary': """
        To Set Partner Group""",
    'description': """
        To filter data partner visualization
    """,
    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'company',
    'version': '18.0.0.0',
    'depends': [
        'base',
        'contacts'
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/res_groups.xml',
        'security/ir_rule.xml',
        'views/partner_group_views.xml',
        'views/res_partner_views.xml',
        'views/partner_view.xml',
        'views/res_users_views.xml'
            ],
    'license': 'AGPL-3',
    'installable': True,
    'application': False
}
