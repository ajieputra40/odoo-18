{
    'name': 'Duty Roster Warning Email',
    'version': '1.0',
    'category': 'Custom',
    'summary': 'Notify Service Managers of warning employees via email',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        'views/duty_roster_config_views.xml',
        'data/duty_roster_config_data.xml',
        'data/duty_roster_warning_cron.xml',
    ],
    'installable': True,
    'application': False,
}
