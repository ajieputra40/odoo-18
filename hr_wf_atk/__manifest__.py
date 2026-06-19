{
    "name": "ATK Request Workflow",
    "summary": "Simple workflow for requesting ATK (Alat Tulis Kantor)",
    "version": "18.0.1.0.0",
    "category": "Human Resources",
    "author": "Internal",
    "depends": [
        "base",
        "mail",
        "hr_wf_super_admin",
    ],
    "data": [
        "security/rules.xml",
        "security/ir.model.access.csv",
        "data/sequence.xml",
        "views/atk_request_view.xml",
        "views/atk_stock_views.xml",
    ],
    "installable": True,
    "application": True,
}
