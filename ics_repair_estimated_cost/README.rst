=========================
ICS Repair Estimated Cost
=========================

This module enhances Odoo's Repair module by providing cost estimation and repair time tracking functionalities.

.. contents::
   :local:

Key Features
------------

**Estimated Cost Tab**
* A new "Estimated Cost" tab is added to the Repair Order form.
* It gives a preliminary cost estimation for the repair, based on the parts and services to be used.
* If a part is covered by warranty, its cost is automatically excluded from the estimate, providing transparency to the customer.

**Repair Duration Tracking**
* "Start Repair Date" and "End Repair Date" fields are added to the Repair Order form.
* These fields are automatically populated when the user clicks the "Start Repair" and "End Repair" buttons.
* This helps in tracking the actual time spent on a repair.

Configuration
-------------

1. Install the "ICS Repair Estimated Cost" module.
2. No further configuration is required.

Usage
-----

**Estimated Cost**

1. Navigate to the "Repair" module.
2. Create a new Repair Order or open an existing one.
3. In the "Parts" tab, add the products needed for the repair.
4. If a part is added via a warranty claim, it will be automatically marked as under warranty.
5. Click on the "Estimated Cost" tab.
6. You will see a list of the estimated costs for each part. Parts covered by warranty will have a cost of 0. The total estimated cost for the repair will be displayed at the bottom.

**Repair Duration**

1. On the Repair Order form, click the "Start Repair" button when work begins. The "Start Repair Date" will be recorded.
2. Once the repair is complete, click the "End Repair" button. The "End Repair Date" will be recorded.