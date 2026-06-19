===========================
ICS DMS ATPM Partner Sync (CE)
===========================

Short Description
-----------------

This module handles core synchronization between DMS and ATPM for key business objects, including Partners, Products, Purchase Orders, Sales Orders, and Delivery Orders.
It enables controlled data exchange using external IDs and automatic push logic during key business events.

Configuration
--------------
Install the module ics_dms_atpm_partner_sync_ce.

- Make sure ATPM-related master data (Company, Taxes, UoM, Products) already has External IDs.

- Enable ATPM Registered flags on records that should be synchronized.

Usage
-----
Product
Products without an ATPM External ID can be manually pushed using Register to ATPM action.
After successful sync, the product is marked as ATPM Registered.

Partner
When ATPM Registered is enabled:

Partner data is automatically pushed to ATPM on create or update.
Returned ATPM Partner ID is stored locally.

Purchase Order
On confirmation, Purchase Orders related to ATPM dealers are automatically pushed to ATPM.
The PO is marked as ATPM Registered after a successful push.

Sales Order
Sales Orders marked as ATPM Registered are synced to ATPM on create and update.
Order lines, taxes, totals, and customer data are included in the payload.

Delivery Order
When validating an outgoing delivery:
The related Sales Order is pushed to ATPM.
Lot / serial information is included if available.
Sync only runs for ATPM-registered companies.

Supported Models
---------------
res.partner
product.template
purchase.order
sale.order
stock.picking

Technical Overview
---------------
Uses External ID–based upsert to avoid duplication.
Sync is triggered by business events (create, write, confirm, validate).
Payloads are built per record and sent in bulk where applicable.
Designed to be modular and safe, so failures in one object do not affect others.
Fully compatible with multi-company and integration-first architecture.