from odoo import fields, models


class IdpOpexActivity(models.Model):
    _name = "idp.opex.activity"
    _description = "Continental Power OPEX Activity"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("idp_opex_activity_code_uniq", "unique(code)", "Activity code must be unique."),
    ]


class IdpOpexExpenseType(models.Model):
    _name = "idp.opex.expense.type"
    _description = "Continental Power OPEX Expense Type"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("idp_opex_expense_type_code_uniq", "unique(code)", "Expense type code must be unique."),
    ]


class IdpOpexPeriod(models.Model):
    _name = "idp.opex.period"
    _description = "Continental Power OPEX Period"

    name = fields.Char(required=True, help="Example: May 2026")
    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)
    active = fields.Boolean(default=True)
