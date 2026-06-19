=======================
ICS Sale Status History
=======================

Short Description
=================

This module enhances the standard Odoo Sales application by adding a mechanism to track the history of quotation and sales order status changes. It provides a clear and detailed audit trail for each sales document, improving traceability and accountability.

The primary purpose is to log every modification to the "Status" field of a Sales Order, from "Quotation" to "Sales Order" and "Locked." This history is stored in a new "State Change History" tab on the Sales Order form.

The main workflow is as follows:
1. A user creates a new quotation. The initial status is automatically logged in the "State Change History" tab.
2. Whenever a user modifies the quotation or sales order status (e.g., by confirming the sale, locking it, or canceling it), a new record is created in the history.
3. Each history record includes the new status, the user who made the change, and the date and time of the change.

This allows sales managers and administrators to easily review the lifecycle of a sales document without needing to check the general log notes.

.. contents::
   :local:

Configuration
=============

No special configuration is required to use this module. Follow these steps to install it:

1. Ensure the "Sales" (sale) module is installed in your Odoo environment.
2. Install the "ICS Sale Status History" (ics_sale_status_history) module.
3. No further settings or permissions need to be activated. The module works automatically after installation.

Usage
=====

To access the features of this module, follow these steps:

1. Navigate to the **Sales** application from the Odoo dashboard.
2. Open any existing Sales Order or create a new one.
3. On the Sales Order form, you will find a new tab named **"State Change History."**
4. Click on this tab to view a list of all status changes for that specific document.

The history is displayed in a table with the following columns:
- **Quotation Status:** The status of the sales order at that point in time.
- **Change By:** The user who performed the status change.
- **Change Date:** The date and time when the status was changed.

This feature is available to all users with access to the Sales Order document. No special filters or menus are needed to view the history.
