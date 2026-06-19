# Copyright 2018-2019 ForgeFlow, S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl-3.0).

{
    "name": "SPK Printing",
    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    "version": "18.0.0.0.1",
    "summary": "Use this module to have notification of requirements of "
    "materials and/or external services and keep track of such "
    "requirements.",
    "category": "Sales",
    "depends": ["ics_surat_pesanan_kendaraan"],
    "data": [
        "data/report_paperformat.xml",
        "data/report_data.xml",
        "report/ir_actions_report.xml",
        "report/ir_actions_report_templates.xml",
        "report/ir_actions_report_templates_inherit.xml",
        "views/product_category_views.xml"
    ],
    "license": "LGPL-3",
    "installable": True,
    "application": False,
}
