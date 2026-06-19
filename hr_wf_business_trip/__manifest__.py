# -*- coding: utf-8 -*-
{
    'name': 'HR Workflow - Business Trip',
    'version': '18.0.1.0.0',
    'summary': 'Business Trip (Perjalanan Dinas) workflow with settlement reminder',
    'category': 'Human Resources',
    'author': 'Gladys Amanda Junita',
    'website': 'https://yourcompany.com',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'mail', 'employee_duty_roaster'],
    'data': [
        # 'security/groups.xml',
        'security/ir.model.access.csv',
        'security/rules.xml',
        'data/business_trip_sequence.xml',
        'data/settlement_cron.xml',
        'views/business_trip_views.xml',
    ],
    'installable': True,
    'application': False,
}
