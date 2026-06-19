# -*- coding: utf-8 -*-
{
    'name': "Surat Pesanan Kendaraan - DMS",
    'summary': """
        Manage Vehicle Purchase Orders""",
    'description': """
        This module provides features to manage and customize vehicle purchase orders based on company type,
        including configuration of product categories, templates, and attributes, as well as integration with
        sales and stock management.""",
    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'Sales',
    'version': '18.0.0.2',
    'depends': [
        'base',
        'account',
        'sale',
        'sale_stock',
        'product',
        'stock',
        'hr',
        'ics_base_automotive_company'
    ],
    'data': [
        'data/ir_sequence.xml',
        'security/ir.model.access.csv',
        'security/terms_condition_security.xml',
        'views/account_move_views.xml',
        'views/product_category_views.xml',
        'views/product_template_views.xml',
        'views/product_attribute_views.xml',
        'views/res_company_views.xml',
        'views/sale_order_views.xml',
        'views/stock_lot_views.xml',
        'views/terms_condition_views.xml',
        'views/res_config_settings_views.xml'
            ],
    'assets': {
        'web.assets_backend': [
            'ics_surat_pesanan_kendaraan/static/src/components/**/*',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'application': False
}