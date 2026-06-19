{
    "name": "Repair: Technician Assignment",
    "version": "18.0.1.0.0",
    "category": "Inventory/Repairs",
    "sequence": 10,
    "summary": "Add Technician (M2M) on Repair Orders and require on Confirm",
    "description": """
        - Adds Technician (Many2many to Employees) on Repair Orders.
        - Not required on save.
        - Mandatory on Confirm.
        - Extra menu "Technician" under Repairs/Orders showing Confirmed/Under Repair/Done/Cancel.
    """,
    "author": "ICS Compute - Gladys Amanda Junita",
    "website": "https://www.icscompute.com",
    "license": "LGPL-3",
    "depends": ["repair", "hr"],
    "data": [
        "security/security.xml",
        "views/repair_order_views.xml",
    ],
    "installable": True,
}
