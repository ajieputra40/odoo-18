{
    'name': 'Vehicle Master Data',
    'version': '1.0',
    'depends': ['base', 'hr', 'base', 'purchase'],
    'author': 'Ajie Putra Perdana',
    'category': 'Custom',
    'data': [
        'views/vehicle_data_views.xml',
        'views/project_master_views.xml',
        'views/hr_employee_views.xml',
        'security/ir.model.access.csv',
        'views/vendor_master_views.xml',
    ],
    'installable': True,
    'auto_install': False,
}
