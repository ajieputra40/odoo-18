# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class ICSDealerCompany(models.Model):
    _name = "dms.dealer.company"
    _description = "Dealer Company (ATPM)"
    _order = "create_date desc"

    ics_dealer_id = fields.Char(string="Dealer ID")
    name = fields.Char(string="Dealer Name", required=True)
    ics_company_type = fields.Selection(
        [
            ("dealer", "Dealer, Sparepart & After Sales Services"),
        ],
        string="Company Type",
        readonly=True,
        default="dealer",
    )

    street = fields.Char(string="Street")
    street2 = fields.Char(string="Street2")
    city = fields.Char(string="City")
    state_id = fields.Many2one("res.country.state", string="State")
    zip = fields.Char(string="ZIP")
    country_id = fields.Many2one("res.country", string="Country")

    ics_tax_id = fields.Char(string="Tax ID")
    ics_seller_tku_id = fields.Char(string="ID TKU Penjual")
    ics_company_reg = fields.Char(string="Company ID")

    currency_id = fields.Many2one("res.currency", string="Currency", required=True, default=lambda self: self.env.company.currency_id.id)

    phone = fields.Char(string="Phone")
    mobile = fields.Char(string="Mobile")
    email = fields.Char(string="Email")
    website = fields.Char(string="Website")
    external_id = fields.Char(string="External ID")

    parent_id = fields.Many2one("dms.dealer.company", string="Parent Company")
    color = fields.Char(string="Color", default="#FFFFFF")

    active = fields.Boolean(default=True)
    is_registered = fields.Boolean()
    ics_latest_sync = fields.Datetime(string="Latest Sync", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Partner")
    company_id = fields.Many2one("res.company", string="Company", default=lambda self: self.env.company.id, readonly=True)

    ics_flag_chart_of_account = fields.Boolean(string="Chart of Account", default=True)
    ics_flag_journal = fields.Boolean(string="Journal", default=True)
    ics_flag_taxes = fields.Boolean(string="Taxes", default=True)
    ics_flag_uom = fields.Boolean(string="UoM Categories & UoM", default=True)
    ics_flag_product_categories_products = fields.Boolean(string="Product Categories & Product", default=True)
    ics_flag_product_variants_attributes = fields.Boolean(string="Product Variant & Attributes", default=True)
    ics_flag_warranty_mgmt = fields.Boolean(string="Warranty Management", default=True)
    ics_flag_partner_group_partner = fields.Boolean(string="Partner Group & Partner", default=True)
    ics_flag_generate_dms_customer = fields.Boolean(string="Generate DMS Customer", default=True)
    ics_flag_generate_po = fields.Boolean(string="Generate Purchase Orders", default=True)
    ics_flag_generate_so = fields.Boolean(string="Generate Sales Order", default=True)
    ics_flag_general_conf_default = fields.Boolean(string="General Configuration Default", default=True)
    ics_create_as_user_id = fields.Many2one("res.users", string="Create as", default=lambda self: self.env.ref("base.user_root", raise_if_not_found=False))

    status = fields.Selection([('new', 'New'), ('sync', 'Sync')], default='new', string="Status", tracking=True)

    gc_sales_tax_id = fields.Many2one(
        "account.tax",
        string="Sales Tax",
        domain=[("type_tax_use", "=", "sale")],
    )

    gc_purchase_tax_id = fields.Many2one(
        "account.tax",
        string="Purchase Tax",
        domain=[("type_tax_use", "=", "purchase")],
    )
    
    gc_exch_diff_journal_id = fields.Many2one("account.journal", string="Exchange Diff. Journal")
    gc_exch_gain_account_id = fields.Many2one("account.account", string="Exchange Gain Account")
    gc_exch_loss_account_id = fields.Many2one("account.account", string="Exchange Loss Account")
    gc_bank_suspense_account_id = fields.Many2one("account.account", string="Bank Suspense")
    gc_internal_transfer_account_id = fields.Many2one("account.account", string="Internal Transfer")
    gc_def_exp_journal_id = fields.Many2one("account.journal", string="Deferred Expense Journal")
    gc_def_exp_account_id = fields.Many2one("account.account", string="Deferred Expense Account")
    gc_def_exp_generate_entries = fields.Selection([('bill_validation', 'On bill validation'), ('manual_grouped', 'Manually & Grouped')], string="Deferred Expense - Generate Entries")
    gc_def_exp_based_on = fields.Selection([('days','Days'), ('months','Months'), ('full_months','Full Months')], string="Deferred Expense - Based On")
    gc_def_rev_journal_id = fields.Many2one("account.journal", string="Deferred Revenue Journal")
    gc_def_rev_account_id = fields.Many2one("account.account", string="Deferred Revenue Account")
    gc_def_rev_generate_entries = fields.Selection([('bill_validation', 'On bill validation'), ('manual_grouped', 'Manually & Grouped')], string="Deferred Revenue - Generate Entries")
    gc_def_rev_based_on = fields.Selection([('days','Days'), ('months','Months'), ('full_months','Full Months')], string="Deferred Revenue - Based On")
    gc_inv_disc_customer_account_id = fields.Many2one("account.account", string="Invoice Line Discount - Customer Invoices")
    gc_inv_disc_vendor_account_id = fields.Many2one("account.account", string="Invoice Line Discount - Vendor Bills")
    gc_early_discount_gain_account_id = fields.Many2one("account.account", string="Early Discount Gain")
    gc_early_discount_loss_account_id = fields.Many2one("account.account", string="Early Discount Loss")
    gc_leasing_transfer_journal_id = fields.Many2one("account.journal", string="Leasing Transfer Journal")
    gc_leasing_invoice_journal_id = fields.Many2one("account.journal", string="Leasing Invoice Journal")
    gc_leasing_account_id = fields.Many2one("account.account", string="Leasing Account")
    gc_leasing_product_id = fields.Many2one("product.product", string="Leasing Product")
    gc_partner_group_id = fields.Many2one("res.partner.category", string="Partner Group")
    gc_so_dp_account_id = fields.Many2one("account.account", string="SO Down Payment Account")
    gc_so_dp_journal_id = fields.Many2one("account.journal", string="SO Down Payment Journal")
    gc_stock_income_account_id = fields.Many2one("account.account", string="Stock Income Account")
    gc_stock_expense_account_id = fields.Many2one("account.account", string="Stock Expense Account")
    gc_stock_valuation_account_id = fields.Many2one("account.account", string="Stock Valuation Account")
    gc_stock_journal_id = fields.Many2one("account.journal", string="Stock Journal")
    gc_stock_input_account_id = fields.Many2one("account.account", string="Stock Input Account")
    gc_stock_output_account_id = fields.Many2one("account.account", string="Stock Output Account")


    def _build_company_payload(self):
        return {
            "external_id": self.external_id or f"atpm-company-{(self.name or '').strip()}",
            "name": self.name,
            # "code": self.dms_company_code or None,

            # 🏦 Currency & country
            "currency": (self.currency_id and self.currency_id.name) or "IDR",
            "country_code": (self.country_id and self.country_id.code) or "ID",

            # 🧾 Identifiers
            "atpm_id": self.id,
            "x_atpm_registered": True,
            "x_atpm_company": self.env.company.name,
            "company_type": "dealer",

            # 🏠 Address fields
            "street": self.street or "",
            "street2": self.street2 or "",
            "city": self.city or "",
            "state": self.state_id.name if self.state_id else "",
            "state_code": self.state_id.code if self.state_id else "",
            "zip": self.zip or "",
            "country_name": self.country_id.name if self.country_id else "",

            # ☎️ Contact info
            "phone": self.phone or "",
            "mobile": self.mobile or "",
            "email": self.email or "",
            "website": self.website or "",
            "parent_name": self.parent_id.name or "",

            # 🧾 Tax & Registration
            "tax_id": self.ics_tax_id or "",
            "seller_tku_id": self.ics_seller_tku_id or "",
            "company_reg": self.ics_company_reg or "",

            # 🎨 Display metadata
            "color": self.color or "#FFFFFF",
            "active": self.active,

            "partner_external_id": f"partner:{self.env.cr.dbname}:{self.partner_id.id}" if self.partner_id else None,
            "partner_id": self.partner_id.id,
        }
    
    def _build_coa_payload(self):
        self.ensure_one()

        accounts = self.env["account.account"].search([
            ("ics_dms_integration", "=", True),
            ("company_ids", "in", [self.env.company.id]),
        ])

        return [
            acc._dms_build_payload()
            for acc in accounts
            if acc._dms_build_payload()
        ]
    
    def _build_tax_payload(self):
        self.ensure_one()

        taxes = self.env["account.tax"].search([
            ("ics_dms_integration", "=", True),
            ("company_id", "=", self.env.company.id),
        ])

        payload_lines = []
        for tax in taxes:
            line = tax._dms_build_payload()
            if line:
                payload_lines.append(line)

        return payload_lines

    def action_connect_to_dms(self):
        Connector = self.env["ics.dms.connector"]  # HTTP client (X-API-Key)
        for rec in self:
            if not rec.active:
                raise UserError(_("Inactive dealer cannot be synced."))

            # ✅ CASE A: already registered → update DMS record
            if rec.ics_dealer_id:
                try:
                    payload = rec._build_company_payload()
                    payload["id"] = rec.ics_dealer_id
                    payload["atpm_id"] = rec.id
                    payload["x_atpm_registered"] = True
                    payload["x_atpm_company"] = rec.env.company.name

                    update_payload = {"data": [payload]}
                    resp = Connector.dms_post("/ics/dms/v1/company/upsert", update_payload)
                    coa_payload = {"company_id":rec.ics_dealer_id,"data": rec._build_coa_payload()}
                    if coa_payload["data"]:
                        Connector.dms_post("/ics/dms/v1/coa-company/upsert", coa_payload)

                    tax_payload = {
                        "company_id": rec.ics_dealer_id,
                        "data": rec._build_tax_payload()
                    }
                    if tax_payload["data"]:
                        Connector.dms_post("/ics/dms/v1/tax-company/upsert", tax_payload)

                    if not resp:
                        raise UserError(_("No response from DMS during update."))

                    rec.write({
                        "is_registered": True,
                        "status": "sync",
                        "ics_latest_sync": fields.Datetime.now(),
                    })

                    return {
                        "type": "ir.actions.client",
                        "tag": "display_notification",
                        "params": {
                            "title": _("Sync Successful"),
                            "message": _("Dealer %s has been successfully updated in DMS.") % rec.name,
                            "type": "success",
                            "sticky": False,
                        },
                    }

                except Exception as e:
                    raise UserError(_("Update Dealer ke DMS gagal: %s") % e)

            # ✅ CASE B: not yet registered → create/upsert
            try:
                payload = rec._build_company_payload()
                resp = Connector.dms_post("/ics/dms/v1/company/upsert", payload)

                new_id = None
                if isinstance(resp, dict):
                    if resp.get("id"):
                        new_id = resp["id"]
                    elif isinstance(resp.get("data"), list) and resp["data"]:
                        first = resp["data"][0]
                        if isinstance(first, dict):
                            new_id = first.get("id") or first.get("so_id")
                    elif isinstance(resp.get("data"), dict):
                        data = resp["data"]
                        if isinstance(data.get("object_id"), list) and data["object_id"]:
                            first = data["object_id"][0]
                            if isinstance(first, dict):
                                new_id = first.get("id")
                        if not new_id and data.get("id"):
                            new_id = data["id"]

                coa_payload = {"company_id":new_id,"data": rec._build_coa_payload()}
                if coa_payload["data"]:
                    Connector.dms_post("/ics/dms/v1/coa-company/upsert", coa_payload)

                tax_payload = {
                    "company_id": new_id,
                    "data": rec._build_tax_payload()
                }
                if tax_payload["data"]:
                    Connector.dms_post("/ics/dms/v1/tax-company/upsert", tax_payload)

                if not new_id:
                    raise UserError(_("DMS tidak mengembalikan ID company. Respons: %s") % (str(resp)[:500]))

                rec.write({
                    "ics_dealer_id": int(new_id),
                    "is_registered": True,
                    "status": "sync",
                    "ics_latest_sync": fields.Datetime.now(),
                })

                # ✅ Return notification to frontend instead of True
                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": _("Sync Successful"),
                        "message": _("Dealer %s has been successfully registered in DMS.") % rec.name,
                        "type": "success",
                        "sticky": False,
                    },
                }

            except Exception as e:
                raise UserError(_("Create/Upsert Dealer di DMS gagal: %s") % e)

    @api.model
    def create(self, vals):
        """Automatically create res.partner when new Dealer Company is created"""
        rec = super(ICSDealerCompany, self).create(vals)

        if not rec.partner_id and rec.name:
            partner = rec.env["res.partner"].create({
                "name": rec.name,
                "street": rec.street,
                "street2": rec.street2,
                "city": rec.city,
                "zip": rec.zip,
                "state_id": rec.state_id.id,
                "country_id": rec.country_id.id,
                "phone": rec.phone,
                "mobile": rec.mobile,
                "email": rec.email,
                "company_type": "company",
            })
            rec.partner_id = partner.id

        return rec