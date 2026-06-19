ICS Biro Jasa Request
=====================

Short Description
-----------------
Direct use: sales administrators confirm SPK-based vehicle orders and automatically receive a linked `biro.jasa.request` record that tracks customer identity, vehicle attributes, and legal document handover progress. Indirect use: purchasing supervisors follow up the request, raise the corresponding purchase request and purchase order, and keep sales reps informed through automated emails.

The record captures fields such as `sale_order_id`, `partner_id`, `stnk_bpkb_name_id`, `purchase_request_id`, `purchase_order_id`, and `state` (Draft → Waiting PR → PR → Waiting PO → Done/Cancelled). Submitting a request opens a purchase request with the configured Biro Jasa service product, while confirming the purchase order marks the request as done and notifies the salesperson.

.. contents::
   :local:

Configuration
-------------
1. Install the dependencies (`sale`, `purchase`, `purchase_request`, `ics_surat_pesanan_kendaraan`) alongside this module.
2. Create a service-type product to represent the Biro Jasa fee if none exists.
3. Open `Accounting → Configuration → Settings`, locate the *Biro Jasa Request* block, and assign the product in `Product` (stored as `company_id.biro_jasa_product_template_id`).
4. Grant purchasing users the proper partner group or Purchase access so they can submit purchase requests and receive the notification emails.

Usage
-----
- From `Sales → Orders`, confirm a sales order whose line belongs to the `spk` commercial category to create the related Biro Jasa Request automatically.
- Use the *Biro Jasa* smart button on the sales order to review the request, trigger `Submit` when you are ready to raise a purchase request, or reset/cancel when necessary.
- Purchasing can access the dedicated list via `Purchase → Biro Jasa Request` (also mirrored under Sales). The form shows customer data, vehicle identifiers, and PR/PO links.
- When the purchase request is approved it moves the request to *PR*, and confirming the resulting purchase order closes the request and emails the salesperson.
