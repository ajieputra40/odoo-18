# -*- coding: utf-8 -*-
{
    'name': 'HR Workflow - Reimbursement',
    'version': '18.0.1.0.0',
    'summary': 'Reimbursement request and approval workflow',
    'category': 'Human Resources',
    'author': 'Gladys Amanda Junita',
    'website': 'https://yourcompany.com',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'mail', 'employee_duty_roaster', 'hr_wf_super_admin'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/rules.xml',
        'data/reimbursement_sequence.xml',
        'views/reimbursement_views.xml',
        'wizard/reimbursement_cancel_wizard_view.xml',
    ],
    'installable': True,
    'application': False,
}
