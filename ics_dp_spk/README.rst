ICS DP SPK
==========

Short Description
-----------------
ICS DP SPK aligns the down payment request workflow with SPK-based sale orders. Direct users such as finance or DP officers can create and follow up `so.downpayment` records with the SPK number surfaced automatically, while sales managers indirectly benefit by seeing down payment readiness directly on each SPK order. The usual flow starts when an SPK sale order is created with an `spk_number`; opening or creating the related down payment request shows a read-only `SPK No.` field, and users can save, submit, or discard the request from the pop-up footer actions. On the sale order form the legacy down payment page is hidden, and the SPK payment information block now displays the `dp_journal_ids`, `dp_transfer_to_ids`, and `dp_amount_total` fields so that stakeholders can review how the financing is distributed.

Table of Contents
-----------------
.. contents::
   :local:

Configuration
-------------
1. Go to Apps ▸ Update Apps List and make sure the dependencies `ICS DP Request` (`ics_dp_request`) and `ICS Surat Pesanan Kendaraan` (`ics_surat_pesanan_kendaraan`) are installed and up to date.
2. Install `ICS DP SPK` from the Apps dashboard; the module will extend the shared `so.downpayment` forms and the SPK sale order view automatically.
3. Verify that the `Down Payment Request` forms delivered by `ICS DP Request` remain active (Settings ▸ Technical ▸ User Interface ▸ Views) so the inherited `SPK No.` field and footer buttons load correctly; unarchive them if they were previously hidden.

Usage
-----
- Open any SPK sale order in the Sales app; under the Payment Information section you now see the `Down Payment Journals`, `Transfer To`, and `Total Down Payment` fields rendered with tags and monetary widgets.
- From the DP Request menu (`so.downpayment` records), create or open a down payment request. The read-only `SPK No.` field sits immediately after `Sale Order`, sourcing its value from `sale_order_id.spk_number`.
- Use the pop-up down payment form to `Save`, `Submit`, or `Discard` the request via the footer buttons; submitting continues the approval workflow defined in `ics_dp_request`.
- Because the original Down Payment tab on the sale order form is now hidden, capture and validate down payments exclusively through the DP Request forms to keep SPK orders synchronised.
- Filter down payment records by SPK number or sale order to track which SPK orders are ready for invoicing before handing off to billing.
