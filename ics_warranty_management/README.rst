===================
Warranty Management
===================

Short Description
=================

This module provides a comprehensive solution for managing product warranties within Odoo. It allows you to define warranty terms for products, automatically generate customer warranties upon sale, and process warranty claims, which can lead to repair orders.

Warranties can be defined by a time duration (in months) and/or an odometer limit (in kilometers), making it suitable for a wide range of products, including vehicles.

The primary workflow is as follows:
1.  **Configure Warranty:** Define warranty groups and components, including coverage lines with their warranty durations and/or odometer limits.
2.  **Generate Warranty:** When a product with an active warranty is sold and delivered, a `Customer Warranty` record is automatically created for the customer.
3.  **Claim Request:** If the product fails, the user can create a `Warranty Claim Request` directly from the customer's warranty record. When making a claim, the current odometer reading is required.
4.  **Process Claim:** The claim is reviewed and processed. If approved, it can be linked to an Odoo `Repair Order`, which will store the odometer reading at the time of the claim.
5.  **Accounting Integration:** The module also creates the necessary journal entries for warranty expenses and liabilities, ensuring financial records are accurate.

.. contents::
   :local:

Configuration
=============

To use this module, you need to configure the following:

1.  **Dependencies:** Ensure the following applications are installed:
    *   Sales
    *   Inventory
    *   Repair
    *   Invoicing/Accounting

2.  **Accounting Settings:**
    *   Navigate to `Invoicing --> Configuration --> Settings`.
    *   In the `Default Accounts` section, locate the **Warranty Account** block.
    *   Set the `Warranty Expense Account`, `Warranty Liabilities Account`, and `Warranty Journal`.

3.  **Warranty Groups and Components:**
    *   Navigate to `Sales --> Configuration --> Warranty Management`.
    *   Create `Warranty Groups` to categorize different types of warranties (e.g., "Standard Electronics", "Extended Vehicle").
    *   Create `Warranty Components` to specify the parts or services covered under warranty. For each component, you must define:
        *   **Duration (Months):** The warranty period in months.
        *   **Odometers (KM):** The warranty limit in kilometers.

4.  **Product Configuration:**
    *   Go to the `Sales` or `Inventory` module and open a product you want to offer a warranty for.
    *   Go to the **Warranty** tab.
    *   Check the **Warranty Available** box and select a `Warranty Group`.
    *   Ensure the chosen warranty group has components with the correct duration and odometer limits; these values determine the coverage for any warranties generated from the product.

Usage
=====

Once configured, the module streamlines the entire warranty lifecycle.

**Accessing Warranty Features:**

*   **Sales Module:** You can find `Customer Warranty` and `Warranty Claim Request` menus under `Sales --> Orders`.
*   **Repair Module:** The same menus are also available under `Repair --> Warranty`.

**Customer Warranties:**

*   A `Customer Warranty` is automatically created and can be viewed after a product with a warranty is sold and delivered.
*   These records contain information about the customer, product, lot/serial number, and the warranty start and end dates. The end date mirrors the latest active claim request for that warranty, ensuring coverage reflects real component lifetimes.
*   You can find all warranties under `Sales --> Orders --> Customer Warranty`.

**Warranty Claims:**

1.  **Creating a Claim:**
    *   Open the relevant `Customer Warranty` record.
    *   From here, you can initiate a `Warranty Claim Request`.
    *   When you click the **Claim** button, a wizard will appear asking for the **Odometer Actual (KM)**. This value is mandatory and will be recorded on the resulting repair order.
2.  **Processing a Claim:**
    *   The claim request moves through several stages: `Draft`, `Active`, `In Progress`, `Claim`, `Expired`.
    *   Once a claim is approved (`Claim` state), you can create a `Repair Order` directly from the claim form using the **Repairs** smart button.
3.  **Filtering and Reporting:**
    *   The `Warranty Claim Requests` list view now displays the warranty start date, end date, duration, and odometer limit alongside each request. The view also includes useful filters (by state, customer, product) and grouping options to help you manage claims efficiently.