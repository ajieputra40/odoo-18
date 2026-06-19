ICS Approval Matrix Leasing Request
==================================

Short Description
-----------------
Direct use: leasing coordinators submit leasing requests and route them through a structured approval flow tied to company-specific matrices. Indirect use: approvers and management gain visibility into pending leasing decisions, receive automated emails, and can approve or reject directly from the document or via consolidated approval lists.

The module decorates `leasing.request` with the `approval.matrix.mixin`, adds helper fields (`url_link`, `remaining_approval`, `user_can_approve`), and provides mail templates for request, approval, and rejection notices. When a leasing request is sent for approval, the module evaluates matrices defined for `leasing.request`, creates `approval.matrix.document.approval` records, and freezes the base `action_post` button until approvals complete.

.. contents::
   :local:

Configuration
-------------
1. Install the module alongside `ics_approval_matrix` and `ics_leasing_request`.
2. Assign *Approval Matrix Manager* rights to the users who will maintain the rule sets.
3. From `Approval Matrix → Approval Matrix Rule`, create matrices targeting the `leasing.request` model and outline rule conditions (amount, partner, product types, etc.) with the sequence of approvers.
4. Optionally edit the provided mail templates (`request_approval`, `approving`, `rejecting`) under *Technical → Email* to align with company branding.
5. Confirm that approvers have access to the leasing request menu (`Sales → Leasing → Leasing Requests`) so they can act on pending records.

Usage
-----
- Leasing processors open a request and hit *Submit* (often `button_to_approve`); the request state becomes `to_approve`, level-1 approvers are notified, and the *Approval List* tab shows each approval step.
- Approvers use the header buttons *Approve* / *Reject* when `user_can_approve` is true; rejecting opens the rejection wizard so they can choose a canned reason.
- After each approval, the next approver receives the notification email; when the minimum per level is satisfied, the request transitions to the next level until all finish.
- Once approvals complete, the standard *Approved* button is re-enabled to post the leasing request (`button_approved` calls `action_post`), unlocking subsequent processes.
- Returning the request to draft clears accumulated approvals, allowing the originator to adjust data before resubmitting.
