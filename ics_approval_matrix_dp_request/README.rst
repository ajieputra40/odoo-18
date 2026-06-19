ICS Approval Matrix DP Request
==============================

Short Description
-----------------
Direct use: sales accounting teams submit down-payment requests (`so.downpayment`) and route them through configurable approval tiers before money is collected. Indirect use: approvers gain timely notifications and a structured view of pending requests, while finance can ensure only authorized deposits proceed to payment registration.

The module applies the `approval.matrix.mixin` to `so.downpayment`, introduces helper fields (`url_link`, `remaining_approval`, `user_can_approve`), and swaps the standard buttons with approval-aware counterparts. Request, approval, and rejection email templates keep stakeholders in sync as requests move through the matrix. When approval completes, the *Pay* button (replacing `action_register_payment`) becomes available to finalize the transaction.

.. contents::
   :local:

Configuration
-------------
1. Install the module with its dependencies `ics_approval_matrix` and `ics_dp_request`.
2. Grant *Approval Matrix Manager* to the user responsible for configuring approval rules.
3. In `Approval Matrix → Approval Matrix Rule`, create matrices targeting `so.downpayment`, defining the rule conditions (amount thresholds, payment types, companies) and sequenced approvers.
4. Tailor the provided request/approval/rejection mail templates if you need custom wording or recipient logic.
5. Verify that approvers can access the Down Payment menu (`Sales → Down Payment Requests`) and have sufficient rights to open records.

Usage
-----
- Users create a down-payment request and click *Submit* (`button_to_approve`); the record enters `to_approve`, approval rows are generated, and the first approvers receive the request email.
- Approvers open the record (or follow the email link), use the header *Approve* / *Reject* buttons when `user_can_approve` is true, and optionally add structured rejection reasons via the wizard.
- Approval progress appears on the *Approval List* tab; after each level signs off the next level receives a notification until every mandatory approver has responded.
- Once the matrix requirements are satisfied, the *Approved* button completes the approval cycle, and a replacement *Pay* button appears to launch the usual payment registration flow.
- Resetting the request to draft removes existing approval lines so the request can be amended and re-submitted through the matrix.
