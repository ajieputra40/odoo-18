Cash Rounding Method Automatic Defaults
=======================================

Short Description
-----------------
The **Cash Rounding Method Automatic Defaults** module simplifies the management of cash rounding in Odoo by allowing companies to define a default rounding method. This method is automatically applied to all new Sales Orders and Invoices, ensuring consistency and reducing manual entry errors.

This module is particularly useful for businesses operating in regions where cash transactions require specific rounding (e.g., rounding to the nearest 0.05 or 1.00). It handles the calculation of the rounding difference and updates the total amounts, including the tax totals widget, to reflect the rounded value.

**Main Workflow:**
1. A default cash rounding method is configured in the Company settings.
2. When a Sales Order or Invoice is created, the system automatically assigns this default method.
3. The module computes the `Rounding` amount and the `Total` (rounded) value.
4. The rounding information is integrated into the Sales Order tax totals for clear customer communication.

.. contents::
   :local:

Configuration
-------------
1. Ensure the **Accounting** and **Sales** modules are installed.
2. The **Cash Rounding** feature is automatically enabled upon installation of this module. You can verify this in:
   - **Accounting > Configuration > Settings**.
   - Under the **Customer Invoices** section, the **Cash Rounding** box will be checked.
3. Define your rounding methods:
   - Go to **Accounting > Configuration > Cash Rounding**.
   - Create the necessary rounding methods (e.g., "Round to 1.00").
4. Set the company default:
   - Go to **Settings > Users & Companies > Companies**.
   - Select your company.
   - In the form view, locate the **Cash Rounding Method (Default)** field and select your preferred method.

Usage
-----
1. **Sales Orders:**
   - Create a new Sales Order (**Sales > Orders > Quotations**).
   - Notice the **Cash Rounding Method** field is automatically filled with the company default.
   - As you add products, the **Rounding** and **Total** fields will update automatically.
   - The rounding adjustment will be visible in the tax totals section at the bottom of the order.

2. **Invoices:**
   - Create a new Invoice (**Accounting > Customers > Invoices**).
   - The **Cash Rounding Method** will be defaulted on the invoice, similar to the Sales Order.
   - The final payment amount will respect the rounding rules defined in the selected method.

3. **Manual Override:**
   - Users can still manually change or remove the cash rounding method on individual Sales Orders or Invoices if a specific transaction requires different treatment.
