=============================
ICS DMS Flags (Outbound Sync)
=============================

Short Description
=================
This module enables selective outbound synchronization from ATPM Odoo to DMS Odoo by introducing a DMS Integration flag (ics_dms_flags_ee_build) on multiple master and configuration models.

When the flag is enabled, the module automatically pushes data changes to DMS using a centralized outbound connector and standardized payloads.

This module does not provide business workflows; it acts purely as a flag-based outbound integration layer.


Configuration
=============
To use this module:

1. Install the module ics_dms_flags_ee_build on ATPM Odoo.

2. Ensure the DMS connector and integration settings are properly configured.

3. Enable the DMS Integration checkbox on records that should be synchronized to DMS.

4. No additional setup is required.

Usage
======
- Open a supported master data form (e.g. Chart of Accounts, Product, Partner).
- Enable the DMS Integration flag.
- On create or update, the record is automatically pushed to DMS.
- Only flagged records are synchronized.
- Synchronization is handled automatically and does not block user transactions if the outbound call fails.
- Outbound Sync Behavior
- Sync is triggered on create and write
- Only records with ics_dms_integration = True are pushed
- Changes are sent using bulk upsert requests-

Supported Models
================
This module adds outbound DMS integration support to:

Chart of Accounts (account.account)
Taxes (account.tax)
Journals (account.journal)
Product Categories (product.category)
Products & Variants (product.template, product.product)
Units of Measure (uom.category, uom.uom)
Each model defines its own payload structure and target DMS endpoint.

Technical Overview
==================

DMS Outbound Mixin
------------------
All supported models inherit from a shared outbound mixin that provides:
1. Centralized outbound push logic

2. Field-change detection

3. Bulk payload handling

4. afe error handling

5. Endpoints

Each model pushes data to its corresponding /ics/dms/v1/*/upsert endpoint.
Payloads use stable external IDs for cross-system consistency.

This module extends existing Odoo forms by adding a DMS section that contains:
ics_dms_integration checkbox
This allows functional users to control which records are synchronized to DMS.
