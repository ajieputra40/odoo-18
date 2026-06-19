=============================================
ICS Leasing: DP Auto-Fill & Leasing Amount
=============================================

Short Description
-----------------

This module streamlines the creation of Leasing Requests by integrating them with Sales Orders and their associated Down Payments.

The primary purpose is to automate the calculation of the leasing amount. It fetches the down payment value from a selected Sales Order and subtracts it from the unit price to determine the final amount to be leased.

**Workflow:**

1.  A user creates a new **Leasing Request** record.
2.  The user selects a **Sales Order** on the Leasing Request form.
3.  The module automatically filters and can auto-select the corresponding **Down Payment** record associated with that Sales Order.
4.  The **Down Payment Amount** is populated in the Leasing Request.
5.  The **Leasing Amount** is then automatically computed as: `Unit Price - Down Payment Amount`.

This automation reduces manual data entry and ensures accuracy in leasing calculations.

.. contents::
   :local:

Configuration
-------------

To use this module, you need to:

1.  Install the module. Dependencies on `ics_leasing_request` and `ics_dp_request` will be handled automatically.
2.  Ensure that the necessary precursor records exist:
    *   A **Sales Order** with at least one **Down Payment** record linked to it.

No special configuration or settings are required beyond installation.

Usage
-----

To use the module's features:

1.  Navigate to the **Leasing Requests** menu.
2.  Create a new Leasing Request or open an existing one.
3.  In the form view, select a **Sales Order** in the `Sales Order` field.
4.  Select the appropriate **Down Payment** from the dropdown list. If only one Down Payment is linked to the Sales Order, it will be selected automatically.
5.  The `Down Payment Amount` and `Leasing Amount` fields will be calculated and populated automatically.
