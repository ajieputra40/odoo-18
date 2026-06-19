Leasing Request
===============

Short Description
-----------------

This module introduces a comprehensive system for managing leasing requests within Odoo. It allows users to create, process, and track financing requests associated with sales, particularly for high-value products like vehicles.

The primary workflow involves:
1.  **Creation**: A leasing request can be created directly or generated from a sales order. It captures key details such as the customer, the leasing company, vehicle/unit price, down payment, and the total amount to be financed.
2.  **Approval Process**: The request follows a status-based workflow (`Draft`, `To be Approved`, `Approved`, `Rejected`). Users submit requests, and authorized approvers review and validate them.
3.  **Invoice Generation**: Once a request is approved, the system can generate a customer invoice for the down payment and a separate invoice for the leasing company for the financed amount.
4.  **Integration**: The module is tightly integrated with Sales and Accounting. It links leasing requests to sales orders and generates the necessary journal entries and invoices, ensuring financial records are accurate.

.. contents::
   :local:

Configuration
-------------

To use this module, some configuration is required.

1.  **User Permissions**:
    - Navigate to `Settings > Users & Companies > Groups`.
    - Assign users to the following groups as needed:
      - **Leasing Request: Own Request**: Allows users to create and manage their own requests. (Part of `Sales / User: Own Documents Only`).
      - **Leasing Request: All Requests**: Allows users to view all leasing requests. (Part of `Sales / User: All Documents`).
      - **Leasing Request: Approver**: Allows users to approve or reject leasing requests.

2.  **Accounting Settings**:
    - Navigate to `Invoicing > Configuration > Settings`.
    - In the `Leasing Request` section, set the following fields:
      - **Transfer Journal**: A journal for recording leasing transfers.
      - **Invoice Journal**: The sales journal to be used for leasing invoices.
      - **Account**: The default receivable account for leasing transactions.
      - **Product**: A default service product used for creating leasing invoice lines.

3.  **Leasing Company Setup**:
    - Create a Partner Group named `LEASING` by navigating to `Contacts > Configuration > Partner Groups`.
    - For each partner that represents a leasing company, assign them to this `LEASING` group. This will make them available in the "Leasing Account" field on the request form.

4.  **Dependencies**:
    - Ensure the following applications are installed: `Invoicing`, `Sales`.

Usage
-----

Once configured, the module can be accessed from two primary locations:

-   `Sales > Orders > Leasing Requests`
-   `Invoicing > Customers > Leasing Requests`

**Creating a Leasing Request**

1.  Navigate to one of the menus above and click "New".
2.  Fill in the required fields:
    - **Leasing Account**: Select the financing company.
    - **Customer Name**: The customer purchasing the item.
    - **Unit Price**: The total price of the product.
    - **Down Payment Amount**: The initial amount paid by the customer.
    - The **Leasing Amount** will be calculated automatically.
3.  Click "Submit" to send the request for approval. The status will change to `To be Approved`.

**Approving a Request**

1.  Users with "Approver" rights can open a request that is in the `To be Approved` state.
2.  Review the details and click "Approve" or "Reject".
3.  If approved, the request moves to the `Approved` state and is ready for invoicing.

**Generating a Leasing Invoice**

1.  From an `Approved` leasing request, an authorized user can generate the invoice for the leasing company.
2.  This action creates a new customer invoice addressed to the leasing company for the financed amount and moves the request to the `Done` state.
