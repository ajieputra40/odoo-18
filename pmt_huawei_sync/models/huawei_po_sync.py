import requests
import logging
from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import datetime
from dateutil import parser  # ✅ add this import at the top
import pytz

_logger = logging.getLogger(__name__)


class HuaweiPurchaseOrder(models.Model):
    _name = "huawei.purchase.order"
    _description = "Huawei Purchase Order"

    po_number = fields.Char(string="PO Number", required=True, index=True)
    vendor_name = fields.Char(string="Vendor Name")
    project_no = fields.Char(string="Project No")
    item_description = fields.Char(string="Item Description")
    unit_price = fields.Float(string="Unit Price")
    quantity = fields.Float(string="Quantity")
    publish_date = fields.Datetime(string="Publish Date")
    currency_code = fields.Char(string="Currency")
    status = fields.Char(string="Shipment Status")

    # 🕒 new field
    last_sync_date = fields.Datetime(string="Last Synced At", readonly=True)

    _sql_constraints = [
        ("unique_po_number", "unique(po_number)", "PO Number must be unique!"),
    ]

    @api.model
    def cron_sync_huawei_po(self):
        """Cron job to sync PO data from Huawei API"""
        url = "https://apigw-scs.huawei.com/api/service/esupplier/findPoList/1.0.0?suffix_path=%2F200%2F1"
        headers = {
            "X-HW-ID": "APP_A03335_1209B2B",
            "X-HW-DATE": "20241212T104550Z",
            "X-HW-SIGN": "2413aada0bcee3c4966b35901bf9012ef9e07dc1ca09bb18262b776903a56b60",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(url, headers=headers, json={})
            if response.status_code != 200:
                raise UserError(f"Huawei API Error: {response.status_code} - {response.text}")

            data = response.json()
            result = data.get("result", [])
            _logger.info(f"🔄 Huawei Sync - Retrieved {len(result)} POs")

            now = fields.Datetime.now()

            for item in result:
                po_number = item.get("poNumber")
                publish_date_str = item.get("publishDate")
                publish_date = False
                if publish_date_str:
                    try:
                        publish_date = parser.parse(publish_date_str)
                        if publish_date.tzinfo:
                            publish_date = publish_date.astimezone(pytz.UTC).replace(tzinfo=None)
                    except Exception as e:
                        _logger.warning(f"Failed to parse publish date '{publish_date_str}': {e}")

                vals = {
                    "po_number": po_number,
                    "vendor_name": item.get("vendorName"),
                    "project_no": item.get("projectNo"),
                    "item_description": item.get("itemDescription"),
                    "unit_price": item.get("unitPrice"),
                    "quantity": item.get("quantity"),
                    "publish_date": publish_date,
                    "currency_code": item.get("currencyCode"),
                    "status": item.get("shipmentStatus"),
                    "last_sync_date": now,  # ✅ update the timestamp
                }

                existing = self.search([("po_number", "=", po_number)], limit=1)
                if existing:
                    existing.write(vals)
                else:
                    self.create(vals)

            _logger.info("✅ Huawei PO sync completed successfully at %s", now)

        except Exception as e:
            _logger.error(f"❌ Huawei Sync Error: {str(e)}")
            raise