from odoo import _, api, fields, models


class BerniagaSubscriptionGate(models.Model):
    _name = "berniaga.subscription.gate"
    _description = "Berniaga Subscription Gate"
    _order = "id desc"

    name = fields.Char(default="Berniaga Subscription Gate", required=True)
    last_sync_date = fields.Date(readonly=True)
    sync_message = fields.Text(readonly=True)

    def sync_from_master_db(self):
        self.ensure_one()
        # TODO: Replace this with a secure RPC/API call to the master database.
        self.write(
            {
                "last_sync_date": fields.Date.context_today(self),
                "sync_message": _("Subscription sync placeholder executed."),
            }
        )
        return True

    @api.model
    def _cron_sync_subscription_status(self):
        record = self.search([], limit=1)
        if not record:
            record = self.create({})
        return record.sync_from_master_db()

