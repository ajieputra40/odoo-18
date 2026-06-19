{
    "name": "ICS Repair Estimated Cost",
    "summary": "Adds an estimated cost tab to repair orders.",
    "version": "18.0.1.1",
    "category": "Operations/Repair",
    "author": "Gemini",
    "depends": [
        "repair",
        'ics_warranty_management'
    ],
    "data": [
        "views/repair_order_view.xml",
        "security/ir.model.access.csv",
    ],
    "installable": True,
    "application": False,
}
