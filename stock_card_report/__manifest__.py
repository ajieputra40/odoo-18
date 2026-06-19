# -*- coding: utf-8 -*-

{
    'name': "Stock Card Report",
    'summary': "Add stock card report on Inventory Reporting.",
    'version': '18.0.0.0',
    'category': "Warehouse",
    'website': "http://www.icscompute.com",
    'author': "ICS Compute",
    'depends': ["stock", "date_range", "report_xlsx_helper"],
    'data': [
        "security/ir.model.access.csv",
        "data/paper_format.xml",
        "data/report_data.xml",
        "reports/stock_card_report.xml",
        "reports/stock_card_report_view.xml",
        "wizard/stock_card_report_wizard_view.xml",
    ],
    'license': 'AGPL-3',
    'installable': True,
}
