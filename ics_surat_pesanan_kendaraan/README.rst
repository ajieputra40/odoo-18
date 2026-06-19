=======================
Surat Pesanan Kendaraan
=======================

Short Description
=================

This module enhances Odoo's Sales application to manage Vehicle Purchase Orders, known as "Surat Pesanan Kendaraan" (SPK). It tailors the sales process for automotive dealers, allowing them to handle vehicle-specific information directly within a sales order.

The primary workflow begins when a product with the "Commercial Category" set to 'SPK' is added to a sales order. This action automatically classifies the order as an SPK and reveals a dedicated "SPK" tab.

In this new tab, users can manage vehicle-specific details, such as:
- SPK Number and Date
- Expected Delivery Date
- Payment Information (Cash or Credit)
- Leasing Company
- Vehicle Registration Details (STNK/BPKB)
- Vehicle Information (Model, Color, Serial Number, Engine Number, etc.)

The module also introduces a "Terms & Condition" feature, allowing pre-defined terms to be attached to an SPK. Key records involved include `sale.order`, `product.template`, `product.category`, `stock.lot`, and a new `terms.condition` model.

.. contents::
   :local:

Configuration
=============

To use this module, you need to configure the following:

1.  **Commercial Category**:
    - Go to `Sales -> Configuration -> Product Categories`.
    - For each relevant category, set the "Commercial Category" field to 'SPK'.
    - When creating a new product, the "Commercial Category" will be inherited from its product category, but you can also set it directly on the product form (`Sales -> Products -> Products`).

2.  **SPK Color Attribute**:
    - Go to `Sales -> Configuration -> Products -> Attributes`.
    - Select the attribute used for vehicle colors (e.g., "Color").
    - Check the "SPK Color" boolean field. This designates the attribute as the primary color identifier for vehicles on the SPK.

3.  **SPK Sequence Number**:
    - This is required for companies with the type 'Dealer, Sparepart & After Sales Services'.
    - Go to `Settings -> Users & Companies -> Companies`.
    - Select your dealer company.
    - In the form, assign a sequence to the "SPK Sequence" field. This sequence will be used to generate unique SPK numbers.

4.  **Default Partner Groups for SPK**:
    - Go to `Sales -> Configuration -> Settings`.
    - In the "Default Partner Group" section, you can set default groups for:
        - **Leasing Account (SPK)**: Partners in this group will be available to select as a leasing company.
        - **STNK/BPKB**: Partners in this group can be selected for vehicle registration purposes.

5.  **Terms & Conditions**:
    - Go to `Sales -> Configuration -> Terms & Condition Description`.
    - Create a new record, set the "Type" to 'SPK', and fill in the content.
    - This record can then be selected on an SPK.

Usage
=====

To create and manage an SPK, follow these steps:

1.  **Create a Sales Order**:
    - Go to the `Sales` application and create a new quotation.

2.  **Add an SPK Product**:
    - In the order lines, add a product that has its "Commercial Category" set to 'SPK'.
    - The system will automatically detect this and change the `Order Type` to 'SPK'.
    - A new "SPK" tab and a "Terms & Condition" tab will appear.
    - **Note**: Only one product with the 'SPK' category is allowed per order.

3.  **Fill in SPK Details**:
    - Navigate to the "SPK" tab.
    - Fill in the required fields:
        - **SPK Date** and **Delivery Date**.
        - **Sales Type**: Choose 'Cash' or 'Credit'. If 'Credit' is selected, the **Leasing Account** field becomes mandatory.
        - **Terms & Condition**: Select the appropriate pre-configured terms.
        - **STNK/BPKB Name**: Select the partner for vehicle registration.

4.  **Confirm the Sale**:
    - Once the quotation is confirmed, the `spk_number` is generated automatically.
    - The vehicle information (Model, Color) is populated based on the product line.

5.  **Process Delivery**:
    - After the delivery (picking) is marked as 'Done', the module automatically retrieves the vehicle's serial number details from the delivery order.
    - The following fields in the "SPK" tab will be updated:
        - **Serial Number**
        - **No. Rangka** (Chassis Number)
        - **No. Mesin** (Engine Number)
        - **Tahun Produksi** (Production Year)

6.  **View Totals**:
    - The tax totals section on the sales order form is customized to clearly display discounts, showing the untaxed amount before and after the discount is applied.
