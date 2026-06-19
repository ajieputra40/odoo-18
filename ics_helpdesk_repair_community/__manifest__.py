# -*- coding: utf-8 -*-
{
    'name': 'Helpdesk Repair Community',
    'summary': 'Integrate helpdesk tickets with warranty repair workflows',
    'version': '18.0.1.0',
    'category': 'Services/Helpdesk',
    'license': 'OPL-1',
    'author': 'Mochammad Saleh',
    'website': 'https://www.icscompute.com',
    'depends': [
        'odoo_website_helpdesk',
        'ics_warranty_management',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/ticket_helpdesk_security.xml',
        'views/ticket_helpdesk_views.xml',
        'views/repair_order_views.xml',
        'views/menuitems.xml',
    ],
    'installable': True,
    'application': False,
}
