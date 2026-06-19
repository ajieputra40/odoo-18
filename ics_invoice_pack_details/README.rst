========================
ICS Invoice Pack Details
========================

Short Description
-----------------

This module enhances customer invoices by displaying detailed information about product packs. When a sales order includes a product pack, this module ensures that the individual components of that pack are listed on the corresponding customer invoice.

The primary workflow is as follows:
1. A user creates a sales order containing a product that is configured as a "pack" (i.e., a bundle of other products).
2. The user generates an invoice from this sales order.
3. The module automatically detects if there are any pack products in the invoice lines or linked sales orders.
4. If product packs are found, a new "Product Pack Details" tab becomes visible on the invoice form.
5. This tab contains a read-only list of all the component products from the packs, along with their quantities, adjusted for the number of packs being invoiced.

.. contents::
   :local:

Configuration
-------------

To use this module, you need to:
1. Install the module.
2. Ensure that the prerequisite modules are installed and configured, including `sale_management`, `product`, and `product_combo_pack`.
3. No special configuration is required for this module to be active.

Usage
-----

To use the module's features:
1. Navigate to the Invoicing menu and open a customer invoice.
2. If the invoice was generated from a sales order containing a product pack, you will see a "Product Pack Details" tab.
3. Click on this tab to view a detailed list of the component products included in the pack(s). This view is read-only and is for informational purposes.
