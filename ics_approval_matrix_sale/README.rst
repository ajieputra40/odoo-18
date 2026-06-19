ICS Approval Matrix Sale
========================

Short Description
-----------------
Direct use: sales teams submit quotations for approval; the module swaps the standard *Confirm* flow for an approval-aware process that creates approval steps, tracks remaining approvers, and dispatches emails when decisions are made. Indirect use: approvers receive actionable notifications with direct links and can approve from the sale order header or from the consolidated approval list.

Key additions include new states (`to_approve`, `rejected`), helper fields (`url_link`, `remaining_approver`, `user_can_approve`), the inherited `approval.matrix.mixin`, and email templates for request/approve/reject events. The workflow becomes: salesperson presses *Confirm*, the module evaluates configured matrices for `sale.order`, queues approvers, and sets the order to *Waiting Approval*. Approvers act in sequence, and once the minimum approval threshold is met the order transitions to `internal_approved` so downstream automation can proceed.

.. contents::
   :local:

Configuration
-------------
1. Install the module with its dependencies `ics_approval_matrix` and `sale`.
2. Assign the *Approval Matrix Manager* group to the functional owner so they can configure rules.
3. Navigate to `Approval Matrix → Approval Matrix Rule` and create matrices targeting `sale.order`; define rule conditions (e.g., amount thresholds) and the approver sequences.
4. Review the three mail templates (`request_approval`, `approving`, `rejecting`) under *Technical → Email* to adapt recipients or wording if needed.
5. Ensure users who must approve have portal access or standard internal accounts so they can open sale orders and act on the approval buttons.

Usage
-----
- Salespeople open quotations in `Sales → Orders → Quotations`, click *Confirm*; the button now calls `button_to_approve`, generating approval records and emailing level-1 approvers.
- Review the *Approval List* tab to see approver rows, who has approved, and any rejection reasons; the header shows an *Approve* and *Reject* button when the current user is next in line.
- Approvers can filter the sale order list with the standard *To Approve* filter (modified to show records where `user_can_approve` is true) or use the notification email links generated from `url_link`.
- Once all required approvals are collected, the *Approved* button becomes available to move the order to `internal_approved`; rejection writes the state to `rejected`, and going back to draft clears approval history.
- The module continually re-sends the request email to the next approver when a prior level finishes, keeping the chain progressing without manual follow-up.
