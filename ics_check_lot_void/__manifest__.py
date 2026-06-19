{
    'name': 'ATPM Warranty Lot Checker',
    'version': '18.0.1.0.0',
    'summary': 'Automatically mark Lot as ATPM Warranty Void when related PO has ATPM Warranty checked',
    'description': """
Automatically sets 'ATPM Warranty = Void' on Lot/Serial Number if it comes from a Purchase Order where ATPM Warranty is checked (True).
""",
    'author': 'ICS Compute - Gladys Amanda Junita',
    'website': 'https://www.icscompute.com',
    'license': 'LGPL-3',
    'category': 'Inventory',
    'depends': [
        'stock',
        'purchase',
        'ics_dms_atpm_warranty_po'
    ],
    'data': [
        'views/stock_lot_view.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
