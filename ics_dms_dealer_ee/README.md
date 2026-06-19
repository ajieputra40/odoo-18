===========================
ICS DMS Dealer Management
===========================

Short Description
-----------------

This module introduces the Dealer Company master data in ATPM Odoo and serves as the central configuration and control point for ATPM ↔ DMS integration at the dealer level.

It provides a dedicated menu to manage dealer information, integration flags, intercompany configuration, and allows manual registration and synchronization of dealer data to DMS.

Configuration
-------------
To use this module:
1. Install the module ics_dms_dealer_ee on ATPM Odoo.
2. Ensure the DMS outbound connector (ics.dms.connector) is properly configured.
3. Access Dealer Companies menu from the DMS integration menu.
4. Create or update Dealer Company records as needed.
No additional technical configuration is required.

Usage
-----
- Navigate to Dealer Companies.
- Create a new Dealer Company record.
The system will automatically create a linked res.partner.

Configure:
- Dealer information
- Integration feature flags
- General accounting and stock defaults
Click Connect to DMS to:
1. Register the dealer in DMS (first time)
2. Update dealer data in DMS (subsequent sync)
3. Successful sync updates the dealer status and latest sync timestamp.

Supported Models
----------------
dms.dealer.company
res.partner (auto-created)
Accounting models (used for configuration references):
account.account
account.journal
account.tax
Product and stock reference models

Dealer Company Features
-----------------------
Each Dealer Company record supports:

1. Dealer master data (address, contact, tax info)
2. Parent–child dealer hierarchy
3. Company & currency mapping
4. Auto-generated ATPM partner
5. Integration status tracking (New / Sync)
6. Latest synchronization timestamp

Integration Flags
-----------------
Dealer-level feature flags control which data and processes are enabled for integration, including:

Chart of Accounts
Journals
Taxes
UoM & UoM Categories
Product Categories & Products
Product Variants & Attributes
Warranty Management
Partner Groups & Partners
Generate DMS Customer
Generate Purchase Orders
Generate Sales Orders
General Configuration Defaults

These flags are used by other integration modules to determine integration behavior per dealer.

DMS Synchronization
-------------------
Dealer synchronization is performed via an outbound API call to DMS.

Endpoint
--------
/ics/dms/v1/company/upsert

Behavior:

- If dealer already has a DMS ID → update existing record
- If not registered → create dealer in DMS
- Uses a structured payload built from dealer master data
- Handles multiple DMS response formats safely
- Errors are handled gracefully and displayed to the user.

Technical Overview
------------------
- Introduces new model dms.dealer.company
- Adds form and list views with a dedicated menu
- Provides a manual sync button (Connect to DMS)
- Uses centralized HTTP connector for outbound calls
- Automatically creates a linked res.partner

Designed as a configuration and control module (no business transactions)