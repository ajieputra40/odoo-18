===========================
ICS ATPM DMS Integration
===========================

Short Description
-----------------
This module acts as an integration gateway on the ATPM Odoo side to communicate with a separate DMS Odoo instance via REST API and authenticated HTTP sessions.

Although the functionality originates from a single wireframe, the technical implementation is isolated into this module to ensure clear separation of concerns, better maintainability, and safer future enhancements.

The primary responsibilities of this module are:

Handling inbound and outbound communication between ATPM and DMS

Managing authentication, upsert logic, and integration logging

Acting purely as an integration layer without business UI or workflow logic


Configuration
-------------
To use this module, you need to:
1. Install the module ics_atpm_dms_ee.

2. Configure integration settings via Settings → General Settings:

    - Peer Base URL (DMS)
    - Inbound API Key
    - Outbound API Key

3. Fill DMS Database, Login, and Password (for session authentication)

Usage
-----
This module works automatically as an integration layer and is not directly used by end users.

It supports two main integration flows:

Inbound (DMS → ATPM)
--------------------
DMS sends REST API requests to ATPM
Requests are authenticated using x-api-key
Payloads are processed using a generic upsert engine
Data is created or updated atomically

Outbound (ATPM → DMS)
---------------------
ATPM calls DMS APIs using a session-based HTTP client
Authentication handled via /web/session/authenticate
Automatic re-authentication and retry on session failure

Key Components

Controllers
-----------

controllers/api.py
Inbound API endpoints for DMS → ATPM integration.

API key authentication
Request validation
Dispatch to upsert engine

controllers/dms_webhook.py
Simple webhook endpoints for connectivity testing.
Ping endpoint
API key validation

Generic Upsert Engine
---------------------
A registry-based upsert mechanism that:
Maps incoming payloads to Odoo models
Searches existing records
Automatically creates or updates records
Ensures consistency and reusability

Supported Endpoints
-------------------

+--------------------------------------+------------------------------+
| Endpoint |                            Description |
+======================================+==============================+
| /ics/dms/v1/partner/upsert            | Upsert res.partner |
+--------------------------------------+------------------------------+
| /ics/dms/v1/product/upsert            | Upsert product.template |
+--------------------------------------+------------------------------+
| /ics/dms/v1/product_attribute/upsert  | Upsert product.attribute |
+--------------------------------------+------------------------------+
| /ics/dms/v1/sale_order/upsert         | Create / update sale.order |
+--------------------------------------+------------------------------+
| /ics/dms/v1/delivery_order/upsert     | Create delivery order |
+--------------------------------------+------------------------------+

All endpoints:
-------------------
Support bulk payloads
Are atomic per request

Models
------
ics.dms.settings
================
Central configuration model for integration settings, stored globally using ir.config_parameter.

ics.dms.connector
=================
HTTP client abstraction for ATPM → DMS communication.

Key features:
Session-based authentication
Per-worker session cache
Auto re-authentication and retry
Centralized error handling

ics.dms.log
===========
Integration logging model used to store:
- Direction (Inbound / Outbound)
- Endpoint
- HTTP status
- Request & response payload
- Error messages

Purpose:
Debugging
Audit trail
Integration monitoring


Warranty Behavior
=================
- When atpm_warranty = True:
- All Sales Order lines are automatically discounted 100%
- Warranty lines are created automatically
- Warranty lines are synchronized with Sales Order line changes
- Lot is auto-assigned if a unique lot is found

sale.order.warranty.line
A new model used to record:
- Product
- Quantity
- Unit of Measure (UoM)
- Lot / Serial Number
- Relation to the Sales Order line
- This model is used for ATPM warranty requirements.

Dealer Company Integration
==========================
dms.dealer.company
Menu: Dealer Companies

Functions:
- Mapping dealer data between DMS and ATPM
- Storing intercompany configuration
- Controlling integration feature flags
- Triggering connect/sync actions to DMS

Feature Flags
=============
Chart of Account
Journal
Taxes
UoM
Product
Warranty Management
Generate PO / SO