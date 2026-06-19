{
    'name': 'Fixed Asset Collection Tools',
    'version': '18.0.2.0.0',
    'category': 'Assets Management',
    'summary': 'Tool for bulk input and tracking of fixed assets by employee',
    'description': """
Fixed Asset Collection Tools

This module allows users to bulk input fixed assets and link them to responsible employees.
Assets include category, brand, type, model, specs, serial number, and asset photo.
""",
    'author': 'PT Putra Mulia Telecommunication',
    'website': 'https://pmt.co.id',
    'depends': [
        'base',
        'hr',
        'employee_duty_roaster',
    ],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'views/fixed_asset_upload_view.xml',
        'views/login_template.xml',
        'views/fixed_asset_employee_view.xml',
        'data/sequence.xml',
        'data/asset_category_data.xml',
        'data/asset_item_data.xml',
        # 'security/fixed_asset_groups.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
