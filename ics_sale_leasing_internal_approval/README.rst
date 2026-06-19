============================
ICS Sale Internal Approval
============================

Short Description
-----------------

This module enhances the sales workflow by introducing an "Internal Approved" status for Sale Orders (SOs).
It is designed to integrate with leasing requests, ensuring that credit-based sales undergo a proper approval process before confirmation.

- **Direct Use Case**: For sales teams managing credit sales, this module enforces an internal approval step after the standard sales process and before the order is confirmed and sent for fulfillment. This ensures that all necessary checks and leasing arrangements are in place.
- **Indirect Use Case**: For accounting and administrative staff, this module provides a clear signal that a sale is ready for invoicing and delivery, particularly when leasing is involved. It also automates the synchronization of statuses between the SO and the Leasing Request, reducing manual tracking.

The main workflow is as follows:

1. A Sale Order with a sales type of "Credit" is created.
2. Instead of direct confirmation, the SO is submitted for internal approval.
3. If leasing is required, a Leasing Request is created from the SO. The SO status changes to "Leasing to Approve."
4. The Leasing Request goes through its own approval process (To Approve -> Approved).
5. Once all associated Leasing Requests are approved, the SO status automatically updates to "Leasing Approved."
6. The SO can then be moved to "Internal Approved," at which point an SPK number is generated.
7. Finally, the "Internal Approved" SO can be confirmed to proceed with delivery and invoicing.

This process involves the following records and fields:

- **Sale Order**: A new `state` field value, `internal_approved`, is added. The `leasing_account_id` is computed from related leasing requests.
- **Leasing Request**: The module extends the existing `leasing.request` model to synchronize its status with the parent Sale Order.

.. contents::
   :local:

Configuration
-------------

To use this module, you need to:

1. Install the module.
2. Ensure all dependencies are installed, including `ics_leasing_request` and `ics_surat_pesanan_kendaraan`.
3. Make sure the "Sales Type" field is available on the Sale Order form and set to "Credit" for relevant orders.
4. No special routes or settings need to be activated beyond the standard Odoo setup for Sales and Accounting.

Usage
-----

Once installed, the module alters the standard sales flow for credit sales:

- **Accessing the Feature**: Navigate to the Sales application.
- **Creating a Credit Sale**: When creating a new quotation, ensure the "Sales Type" is set to "Credit."
- **Submitting for Approval**: Instead of the "Confirm" button, you will see a "Submit" button to move the SO into the approval workflow.
- **Creating a Leasing Request**: From the SO, you can create a Leasing Request. This will change the SO status to "Leasing to Approve."
- **Viewing Status**: The status of the SO will be clearly visible in the list and form views, with a badge indicating the "Internal Approved" state.
- **Filtering**: Users can filter Sale Orders by the "Internal Approved" status to see which orders are ready for the next step.
- **Confirming the Order**: The "Confirm" button will only become available after the leasing process is completed and the SO is in the appropriate state.
