============
SPK Printing
============

Short Description
=================

This module provides the functionality to generate a "Surat Pesanan Kendaraan" (SPK) or Vehicle Order Form as a PDF report directly from a Sales Order in Odoo.

The primary purpose is to create a formal document for vehicle sales, detailing the customer, the vehicle, financial breakdowns, and terms. The module calculates and organizes sales order lines into specific sections like vehicle price, accessories, discounts, and taxes, presenting them in a structured format.

The main workflow is as follows:
1. A user configures product categories with brand logos.
2. A salesperson creates a Sales Order, adding the main vehicle product, any additional accessories, and applicable discounts as separate order lines.
3. Once the Sales Order is confirmed, the user can print the SPK report.
4. The generated PDF includes customer data, vehicle details, a detailed financial breakdown, and sections for signatures and verification.

This involves the `sale.order` record, which gets a new report action, and the `product.category` record, which is extended with a `logo` field.

.. contents::
   :local:

Configuration
=============

To set up the SPK Printing module, follow these steps:

1. **Dependencies**:
   - Ensure the dependent module `ics_surat_pesanan_kendaraan` is installed.

2. **Activate Paper Format**:
   - Go to `Settings > Technical > Reporting > Paper Format`.
   - Make sure the paper format named **SPK A4** is available and configured if needed. The module sets this by default.

3. **Configure Product Categories**:
   - Navigate to `Sales > Configuration > Products > Product Categories`.
   - For each product category that represents a vehicle brand, upload a brand logo:
     - Select a category to open its form view.
     - In the **Logo** field, upload the corresponding image file. This logo will be displayed on the top-right of the SPK report.

4. **Configure Products**:
   - Ensure that products are correctly categorized. The report logic relies on the `commercial_category` field on the product to distinguish between different types of items:
     - `spk`: The main vehicle product.
     - `accessories`: Additional accessories.
     - `discount_dealer`: Specific dealer discounts.
     - `pkb`: BBN / vehicle registration fees.

Usage
=====

To use the module and generate an SPK report:

1. **Navigate to Sales**:
   - Go to the `Sales` module from the main Odoo dashboard.

2. **Create or Select a Sales Order**:
   - Create a new Sales Order or open an existing one.
   - Add the vehicle, accessories, and other items as distinct order lines.
   - Confirm the Sales Order.

3. **Print the SPK Report**:
   - With the confirmed Sales Order open, click on the **Print** button in the action bar.
   - Select **SPK** from the dropdown menu.

The system will generate a PDF file based on the SPK template, which you can then download or print. The report includes all the necessary details from the sales order, customer record, and related vehicle information, formatted for official use.
