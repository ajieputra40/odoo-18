=====================
ICS Sale Pack Details
=====================

Short Description
-----------------

This module enhances Odoo's sales process by providing detailed visibility into the component products of a "Product Pack" directly on the Sales Order.

The primary purpose is to allow users to see a breakdown of all individual items that constitute a pack product when it is added to a sales order. This is useful for inventory management, delivery, and invoicing, ensuring that all components are tracked correctly.

The main workflow is as follows:
1. A user adds a "Product Pack" (a product configured as a pack with several component products) to a Sales Order line.
2. A new tab, "Product Pack Details," automatically appears on the Sales Order form.
3. This tab contains a read-only list displaying each component product of the pack, its required quantity, and its unit of measure.
4. The module correctly calculates the "Delivered" quantity for the pack based on the delivery status of its individual components. A pack is only considered delivered when all its components are delivered.
5. It ensures that the price of the pack from the sales order is correctly transferred to the customer invoice.

.. contents::
   :local:

Configuration
-------------

To use this module, you need to:

1. Install the module and its dependencies. The required dependencies are:
   - `sale_management`
   - `sale_stock`
   - `product`
   - `stock`
   - `account`
   - `product_combo_pack`

2. No special configuration is required after installation. The functionality is automatically activated.

Usage
-----

To use the module's features:

1. **Create a Product Pack**:
   - Navigate to the **Inventory** or **Sales** module.
   - Create a new product and enable the "Is a Pack?" option (this feature comes from the `product_combo_pack` dependency).
   - In the "Pack Products" tab of the product form, add the component products that make up the pack.

2. **Add the Pack to a Sales Order**:
   - Go to the **Sales** module and create a new Sales Order.
   - In the "Order Lines" tab, add the product pack you created.

3. **View Pack Details**:
   - Once the pack product is added to the order line, a new tab named "Product Pack Details" will appear on the Sales Order form.
   - Click on this tab to see a list of all the component products, their quantities, and their units of measure. This list is read-only and is for informational purposes.

4. **Delivery and Invoicing**:
   - When a delivery is created for the sales order, the stock moves will be for the component products, not the main pack product.
   - The "Delivered" quantity on the sales order line for the pack will be updated based on the quantities of the components that have been delivered.
   - When an invoice is created from the sales order, the invoice line for the pack product will correctly reflect the price set on the sales order.
