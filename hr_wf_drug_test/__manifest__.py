# -*- coding: utf-8 -*-
{
    'name': 'HR Workflow - Drug Test',
    'version': '18.0.1.0.0',
    'summary': 'Drug Test Workflow with L1, SRM and IR approvals',
    'category': 'Human Resources',
    'author': 'Gladys Amanda Junita',
    'website': 'https://yourcompany.com',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'mail', 'employee_duty_roaster', 'hr_wf_super_admin'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/rules.xml',
        'data/drug_test_sequence.xml',
        'views/drug_test_views.xml',
        'views/hr_workflow_drug_test_cancel_wizard.xml',
    ],
    'installable': True,
    'application': False,
}
