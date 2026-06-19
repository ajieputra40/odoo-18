{
    'name': 'Training Certificate',
    'version': '1.0',
    'summary': 'Training Certificate Module',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/ir.model.access.csv',

        'views/telecommunication_certificate/telecommunication_certificate_report.xml',
        'views/telecommunication_certificate/telecommunication_certificate_views.xml',
        'views/telecommunication_certificate/telecommunication_certificate_frontend.xml',

        'views/basic_electrical_certificate/basic_electrical_certificate_report.xml',

        'views/first_aid_certificate/first_aid_certificate_report.xml',

        'report/basic_eletrical_certificate_templates.xml',
        'report/first_aid_certificate_templates.xml',
        'report/training_certificate_templates.xml',
        'report/report_paperformat.xml',


        'data/certificate_mail_template.xml',
        'data/sequence.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}