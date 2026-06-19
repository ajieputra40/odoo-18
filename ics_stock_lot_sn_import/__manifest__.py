# encoding: utf-8
# Part of ICS Ask ICS representative for full copyright And licensing details.
{
    "name": "Inventory Lot/SN import - ICS",
    "version": "18.0.0.0",
    'license': 'OPL-1',
    'summary': 'Additional Addons by ICS',
    'sequence': 20,
    'category': 'stock',
    'author': 'Mochammad Saleh',
    'website': 'https://www.icscompute.com',
    "description": """ """,
    'depends': [
        'stock',
        'product_expiry',
        'web'
    ],
    'data': [
        'data/ir.action.server.xml',
        'security/ir.model.access.csv',
        'wizard/operations_import_wizard_views.xml',
        'views/lot_sn_import_views.xml',
        'views/stock_move_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ics_stock_lot_sn_import/static/src/views/*.xml',
            'ics_stock_lot_sn_import/static/src/views/*.js',
        ],
    },
}
