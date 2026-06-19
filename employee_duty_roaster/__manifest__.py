{
    'name': 'Employee Duty Roaster Extension',
    'version': '1.0',
    'depends': ['hr','stock','base', 'hr_greatday_connector'],
    'author': 'Your Company',
    'category': 'Human Resources',
    'description': 'Extends HR Employee with Duty Roaster info fields',
    'data': [
        'views/hr_employee_views.xml',
        'data/region_data.xml',
        'data/employee_sync_cron.xml',
        'security/ir.model.access.csv',
        # 'data/project_master_data.xml',
        # 'security/groups.xml',
    ],
    'installable': True,
    'application': False,
}
