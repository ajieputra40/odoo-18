# ICS DMS API (Community) – Odoo 18

Public HTTP JSON API for receiving master data sync from ATPM (EE).

Auth: header `X-API-Key` must match System Parameter `ics.dms.api_key.inbound.global`.

## Endpoints
- POST `/ics/dms/v1/ping`
- POST `/ics/dms/v1/company/upsert`
- GET  `/ics/dms/v1/company/get`
- GET  `/ics/dms/v1/company/list`
- POST `/ics/dms/v1/accounts/upsert`


Configuration
-------------
Go to Settings → Users
Set the DMS Integration role:
- Administrator: full DMS access
- User: limited DMS access

User groups are automatically managed:

group_dms_admin
group_dms_user

Usage
------
Used by DMS / middleware services to sync data into Odoo
All endpoints:
Require API Key authentication
Support bulk upsert
Are multi-company aware using ::c<company_id>
Records will be:
Updated if already exists
Linked if local data is found
Created if no record exists

Supported Models
----------------
Accounting
account.account (Chart of Accounts)
account.tax, account.tax.group
account.journal
account.payment.method
account.payment.method.line

Product
product.category
product.template
product.product
product.attribute
uom.category
uom.uom
pack.

Warranty
warranty.group
warranty.component

Partner
res.partner
res.partner.category

Security
res.users

Technical Overview
------------------
Role-Based Access Control
Field: dms_integration_role
Automatic group assignment via onchange
Multi-Company Synchronization
External ID format: external_id::c<company_id>
Uses force_company and allowed_company_ids
Safe Upsert Logic
Prevents duplicate records
Avoids unique constraint conflicts
Product Synchronization
Automatically creates product variants if missing
Supports pack/bundle products
Synchronizes cost (standard_price) per company
Resolves taxes per company

Warranty Integration
--------------------
Warranty groups and components are synced per company
Linked consistently via external ID
Outbound Sync Protection
Uses dms_skip_outbound context flag to prevent sync loops
