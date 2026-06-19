===========================
DMS to ATPM Integration
===========================

Short Description
-----------------
This module adds ATPM identification and external reference fields to multiple master data models in Odoo.
It is designed to support DMS–ATPM integration, enabling reliable data synchronization, mapping, and traceability between external ATPM systems and Odoo.

Configuration
-------------
Install the DMS ATPM ID module(ics_dms_atpm_id).

No additional manual configuration is required.
ATPM fields are read-only and intended to be populated via integration or synchronization processes.

Usage
-----
The module exposes the following fields on supported models:

ATPM ID (atpm_id)
External ID (ATPM) (x_external_id)
These fields are used to:
Identify records originating from ATPM
Prevent duplication during sync
Maintain a consistent mapping between ATPM and Odoo records
ATPM information is displayed in the UI under the “ATPM Info” section on each form view.

For companies:
ATPM Registered is automatically computed based on the presence of an external ATPM ID.
ATPM Company links the Odoo company to its corresponding ATPM partner.
Supported 

Accounting
account.account
account.tax
account.journal

Product & Inventory
product.category
product.template
product.product
product.attribute
uom.category
uom.uom

Partner & Company
res.partner
res.partner.category
res.company

Technical Overview
-------------------
Field Extension
Adds atpm_id (Integer, indexed, read-only)
Adds x_external_id (Char, indexed) for external system mapping
Company Registration Logic
Field: x_atpm_registered
Computed automatically based on the existence of x_external_id
UI Integration
ATPM fields are displayed in a dedicated ATPM Info group on each form view
