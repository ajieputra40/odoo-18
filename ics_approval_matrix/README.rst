ICS Approval Matrix
===================

Short Description
-----------------
Direct use: approval administrators configure reusable matrices that map business rules to approver sequences so transactional documents follow consistent, auditable workflows. Indirect use: business documents (sales orders, leasing requests, down-payment requests, custom modules) inherit the `approval.matrix.mixin`, automatically spawning approval records that gate state transitions and collect responses through chatter-ready, portal-aware screens.

Core records include `approval.matrix` (header), `approval.matrix.rule` (field/operator/value criteria), `approval.matrix.approver` (sequenced user pools), and `approval.matrix.document.approval` (generated per document when rules trigger). Additional pieces let you curate `rejection.message` options and launch the `message.post.wizard` to log structured feedback. The typical flow is: determine the target model, add rule rows describing when the matrix applies, assign approvers/topologies, and let documents call `checking_approval_matrix()` to populate approver steps, send notifications, and expose approve/reject actions.

.. contents::
   :local:

Configuration
-------------
1. Install the module together with its dependencies `utm` and `portal` (standard in Odoo enterprise/community).
2. Grant the *Approval Matrix Manager* security group (`group_approval_matrix_manager`) to configuration users; grant *Rejection Message Manager* if they should manage the canned reject reasons.
3. Open `Approval Matrix` from the main menu (web icon in the top bar) and create a matrix: set the name, company, and model (`model_id` or `res_model`).
4. In the *Rules* tab, add conditions (field, operator, value) that must all evaluate to true on the target record; use `m2o_value_id` for many2one comparisons.
5. In the *Approver* tab, add approver rows with sequences, user lists, and minimum approvals; if you rely on department managers, enable *Dept. Manager as Approver* and point to the requester field.
6. (Optional) Maintain rejection reasons under `Settings → Technical → Rejection Messages` if you expose the wizard to approvers.

Usage
-----
- When a model inherits `approval.matrix.mixin`, users see an *Approval List* tab plus approve/reject buttons that respect sequence, minimum approval, and remaining approver logic.
- Approvers receive notifications (via the scheduled server action) and can respond from the document or from the `Approval Matrix Document Readonly` list action (accessible by filtering for their pending approvals).
- Business documents call `checking_approval_matrix()` the first time they enter an approval state; this evaluates matrices for the record/company, creates `approval.matrix.document.approval` entries, subscribes approvers to chatter, and enforces the rule requirement.
- Approval actions update `approved_by_ids`/`rejected_by_ids`, recalculate counters, and can trigger secondary behaviors (mail templates, state changes) defined by inheriting modules.
- Administrators can audit running approvals via `Approval Matrix → Approval Matrix Rule` and by opening individual matrices to inspect generated document approvals in chatter/logs.
