{
    "name": "Recruitment Portal Form",
    "version": "1.0",
    "depends": ["base", "website", "hr", "hr_recruitment"],
    "data": [
        "security/ir.model.access.csv",
        "views/form_template.xml",
        "views/recruitment_external_views.xml",
        "views/website_menu.xml",
        "security/groups.xml",
        "data/hr_recruitment_external_sequence.xml",
        # "views/assets.xml"
    ],
    "application": True,
    "license": "LGPL-3",
}
