# Copyright 2015 ACSONE SA/NV (<http://acsone.eu>)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    'name': "Base report xlsx",
    'summary': "Base module to create xlsx report",
    'website': "http://www.icscompute.com",
    'author': "ICS Compute",
    'category': "Reporting",
    'version': "18.0.0.0.0",
    'external_dependencies': {"python": ["xlsxwriter", "xlrd"]},
    'depends': ["base", "web"],
    'demo': ["demo/report.xml"],
    'assets': {
        "web.assets_backend": [
            "report_xlsx/static/src/js/report/action_manager_report.esm.js",
        ],
    },
    'license': "AGPL-3",
    'installable': True,
}
