from odoo import models, _

class AccountChartTemplate(models.Model):
    _inherit = 'account.chart.template'

    def _load(self, company):
        """
        Extend COA loading so that new companies in DMS automatically copy
        custom fields (atpm_id, x_external_id, ics_dms_integration)
        from ATPM-linked COA entries.
        """
        res = super()._load(company)

        Account = self.env['account.account'].sudo()

        # Get the new company's accounts
        new_accounts = Account.search([('company_id', '=', company.id)])

        for acc in new_accounts:
            # Find the same account code in another company that has atpm_id
            source_acc = Account.search([
                ('code', '=', acc.code),
                ('company_id', '!=', company.id),
                ('atpm_id', '!=', False)
            ], limit=1)

            if source_acc:
                acc.write({
                    'atpm_id': source_acc.atpm_id,
                    'x_external_id': source_acc.x_external_id,
                    'ics_dms_integration': source_acc.ics_dms_integration,
                })

        self.env.cr.commit()  # ensure commit after copy
        self.env['ir.logging'].sudo().create({
            'name': 'COA Sync',
            'type': 'server',
            'dbname': self.env.cr.dbname,
            'level': 'info',
            'message': _(f"✅ COA for company '{company.name}' synced with ATPM atpm_id references."),
            'path': 'account_chart_template._load',
            'func': '_load',
            'line': '0',
        })

        return res