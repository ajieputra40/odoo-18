# -*- coding: utf-8 -*-
{
    'name': 'HR Workflow - Exit Clearance',
    'version': '18.0.1.0.0',
    'summary': 'Employee Exit Clearance Workflow with Paklaring generation',
    'category': 'Human Resources',
    'author': 'Gladys Amanda Junita',
    'website': 'https://yourcompany.com',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'mail', 'employee_duty_roaster', 'hr_wf_super_admin', 'fixed_asset', 'hr_greatday_connector'],
    'data': [
        'security/groups.xml',
        'security/rules.xml',
        'security/ir.model.access.csv',
        'data/exit_clearance_sequence.xml',
        'views/exit_clearance_views.xml',
        'views/hr_workflow_exit_clearance_cancel_wizard.xml',
        # 'data/mail_template.xml'
    ],
    'installable': True,
    'application': False,
}
