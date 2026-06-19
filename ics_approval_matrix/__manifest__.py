# -*- coding: utf-8 -*-
{
    'name': "Approval Matrix",
    'summary': """
        Approval Matrix for any model""",
    'description': """
        Approval Matrix for any model. You just only need call approval_matrix_validation() \n
        version b by AYK only use users so hide field boolean dept_manager_as_approver.
    """,
    'author': "ICS Compute",
    'website': "http://www.icscompute.com",
    'category': 'approval',
    'version': '18.0.0.0',
    'depends': ['utm', 'portal'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/ir_rules.xml',

        'views/approval_matrix.xml',
        'views/approval_matrix_document_approval.xml',

        'views/rejection_message.xml',
        'views/message_post_wizard.xml',

        'wizard/mail_compose_message_views.xml',
        'wizard/rejected_wizard_views.xml',
    ],
    'license': 'AGPL-3',
}
