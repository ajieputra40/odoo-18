===========================
ICS DMS Orders
===========================

Short Description
-----------------
This module displays Sales Orders originating from DMS inside ATPM Odoo for monitoring and reference purposes.

Orders received from DMS are stored in a dedicated model and shown in ATPM under the Orders menu.
This module is read-only in nature and does not create native ATPM sale.order records.

Configuration
-------------
1. Install the module ics_dms_orders_ee on ATPM Odoo.
2. Ensure the following modules are already installed:
- ics_atpm_dms_ee
- ics_dms_dealer_ee
- ics_dms_access_control
3. Ensure DMS → ATPM integration endpoints are active.
No additional system settings are required.

Usage
-----
1. Navigate to DMS → Orders.
2. View sales orders synchronized from DMS.
3. Open an order to see:
- Customer and dealer information
- Order lines
- Invoice & payment details
- Lot / serial number information
4. Data is informational only and cannot be processed as ATPM sales orders.

Supported Models
----------------
dms.order
dms.order.line
dms.order.invoice
dms.order.lot
res.partner (extended with dealer reference)

DMS Order Structure
===================

dms.order
---------
1. Stores DMS sales order header
2. Linked to customer (res.partner)
3. Linked to dealer company (dms.dealer.company)
4. Uses external identifiers for upsert
5. Computes untaxed, tax, and total amounts

dms.order.line
--------------
1. Stores product, quantity, price, discount, and tax info
2. Computes line subtotal and total

dms.order.invoice
-----------------
Stores invoice and payment information from DMS
Supports multiple invoice types:
1. Customer Invoice
2. Leasing Invoice
3. Booking Fee
4. Down Payment

dms.order.lot
-------------
Stores lot / serial number information
Includes additional identifiers such as Dinamo Number