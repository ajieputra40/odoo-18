{
    'name': 'Attendance Geo Tagging',
    'version': '18.0.1.0.0',
    'summary': 'Capture GPS coordinates on employee check-in and check-out',
    'author': 'Your Company',
    'license': 'LGPL-3',
    'depends': ['hr_attendance'],
    'data': [
        'views/hr_attendance_views.xml',
        'security/ir.model.access.csv',
        'views/hr_attendance_action.xml',
        'views/attendance_location_views.xml',
        'views/hr_employee_views.xml',
        'security/hr_attendance_security.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'attendance_geo_tagging/static/src/js/attendance_geo.js',
            'attendance_geo_tagging/static/src/js/current_location_action.xml',
        ],
    },
    'installable': True,
    'application': False,
}