{
    "name": "Berniaga Subscription Gate",
    "version": "18.0.1.0.0",
    "category": "Services/Laundry",
    "summary": "Tenant subscription sync and warning placeholder",
    "license": "LGPL-3",
    "depends": ["berniaga_base"],
    "data": [
        "security/ir.model.access.csv",
        "views/berniaga_subscription_gate_views.xml",
        "data/ir_cron.xml",
    ],
    "application": False,
    "installable": True,
}

