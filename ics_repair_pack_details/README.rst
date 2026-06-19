=======================
ICS Repair Pack Details
=======================

Short Description
=================

This module enhances Odoo's Repair application by providing detailed visibility into the component products of a "Pack" or "Bundle" product within a repair order.

When a product designated as a "Pack" is selected either as the main product to be repaired or as a part in the repair operations, a new tab called "Product Pack Details" becomes visible on the Repair Order form. This tab displays a read-only list of all the individual component products contained within the pack(s), along with their required quantities.

The primary workflow is as follows:
1. A user creates or edits a Repair Order.
2. They select a "Product to Repair" that is configured as a Pack product.
3. Alternatively, or in addition, they add one or more products that are Packs to the "Parts" tab.
4. The "Product Pack Details" tab automatically appears, listing all the components from the specified pack(s). This provides a clear breakdown for technicians and inventory managers.

This functionality relies on the `product_combo_pack` module to define which products are packs and what their components are.

.. contents::
   :local:

Configuration
=============

To use this module, you need to:

1. Install the **ICS Repair Pack Details** module.
2. Ensure its dependencies are installed, primarily the **product_combo_pack** module.
3. Configure products as "Packs". To do this:
   a. Navigate to **Inventory > Master Data > Products**.
   b. Select or create a product.
   c. In the product form, go to the "Pack / BoM" tab.
   d. Check the "Is a Pack?" box.
   e. Add the component products and their quantities in the "Pack Products" list.

No other specific configuration is required for this module to be active.

Usage
=====

To use the feature:

1. Navigate to the **Repair** application from the Odoo dashboard.
2. Create a new Repair Order by clicking the "New" button.
3. In the "Product to Repair" field, select a product that you have previously configured as a "Pack".
4. A new tab, **Product Pack Details**, will appear next to the "Parts" and "Operations" tabs.
5. Click on the **Product Pack Details** tab to view the list of all component products from the selected pack.
6. You can also add another pack product in the **Parts** tab, and its components will also be added to the "Product Pack Details" list.

The list is for informational purposes and is read-only, as it is automatically calculated based on the packs included in the repair.
