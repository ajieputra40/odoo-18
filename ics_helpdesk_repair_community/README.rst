=================================
ics_helpdesk_repair_community
=================================

Short Description
-----------------

This module integrates the Odoo Helpdesk module with the Repair and Warranty modules, allowing users to manage product repairs that originate from customer support tickets.

The primary purpose is to streamline the process of converting a customer issue reported via a helpdesk ticket into a formal repair order, while leveraging existing warranty information.

The main workflow is as follows:
1. A user creates or receives a helpdesk ticket from a customer regarding a product issue.
2. The ticket is assigned the type 'Repair'.
3. The user records the specific product, its Lot/Serial Number, and the current odometer reading on the ticket.
4. The user links existing, active warranty claims associated with the customer and product to the ticket.
5. The system allows for the computation of applicable warranty lines based on the selected claims.
6. A repair order can be generated directly from the ticket. Information such as the customer, product, lot, and odometer reading is automatically passed to the new repair order.
7. The created repair order is linked to the source ticket, providing a clear history and easy navigation between the ticket and the repair.

.. contents::
   :local:

Configuration
-------------

To configure this module, follow these steps:

1. Install the module.
2. Ensure the following dependency modules are installed:
   - `odoo_website_helpdesk`
   - `repair`
   - `ics_warranty_management`.
3. Navigate to `Helpdesk -> Configuration -> Ticket Types`.
4. Create or ensure there is a ticket type named exactly 'Repair'. The main action buttons in the ticket view will only be visible for this ticket type.
5. Ensure users who will handle repairs have the appropriate access rights for the Helpdesk, Repair, and Warranty applications.

Usage
-----

To use the module's features, follow these steps:

1. Navigate to the `Helpdesk` menu.
2. Open an existing ticket or create a new one.
3. On the ticket form, set the `Ticket Type` to `Repair`.
4. Fill in the required fields in the main ticket area:
   - `Customer`
   - `Product`
   - `Lot/Serial Number`
   - `Odometer Actual (KM)`
5. Go to the `Warranty Claim Request` tab.
6. Add one or more active warranty claims that apply to the customer and product.
7. (Optional) Click the `Compute` button to see the specific warranty lines that are covered under the selected claims.
8. To create a repair, click the `Repair` button in the form header. A new repair order will be created and you will be redirected to its form view.
9. To view repair orders associated with this ticket, click the `Repairs` button in the stat button box at the top right.
10. To view all past repairs for the ticket's customer, click the `Repair Historical` button in the form header.
