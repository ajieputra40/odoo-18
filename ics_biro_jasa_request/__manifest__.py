# -*- coding: utf-8 -*-
{
    'name': "Biro Jasa Request",
    'summary': """
        Manage request for Biro Jasa service""",
    'description': """
        This feature is to order Biro Jasa service for each vehicle sales based on company type. 
        This module integrate with purchase request, product category and stock
    """,
    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'Sales',
    'version': '18.0.0.0',
    'depends': ['base',
                'product',
                'account',
                'purchase',
                'purchase_request',
                'sale',
                'ics_surat_pesanan_kendaraan'],
    'data': [
        'data/ir_sequence.xml',
        'data/ir_action_data.xml',
        'data/email_template.xml',
        'security/ir.model.access.csv',
        'views/res_config_settings_views.xml',
        'views/biro_jasa_request_views.xml',
        'views/sale_order_views.xml',
        'views/purchase_request_view.xml'
            ],
    'license': 'AGPL-3',
    'installable': True,
    'application': False
}
