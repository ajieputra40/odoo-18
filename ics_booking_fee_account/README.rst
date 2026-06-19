ICS Booking Fee Account
=======================

Short Description
-----------------
Direct use: accountants configure a default Chart of Account for Booking Fee down payments so that finance clerks post deposits consistently. Indirect use: sales coordinators raising down payment requests rely on the configuration to drive the correct interim account when payments are registered.

The module extends company settings with `dp_booking_fee_account_id`, exposes it in Accounting settings, and adjusts the `so.downpayment` and `dp.payment.register` flows to inject the chosen account whenever the payment type is `booking_fee`.

.. contents::
   :local:

Configuration
-------------
1. Ensure the prerequisites (`ics_dp_request`, `account`, `base_accounting_kit`) are installed.
2. Define or verify the dedicated liability account that should hold booking fee balances.
3. Navigate to `Accounting → Configuration → Settings`, find the Down Payment/Booking Fee section, and select the account in `SO Booking Fee Account`.
4. Save the settings so the value is stored on the company record (`res.company.dp_booking_fee_account_id`).

Usage
-----
- Open a confirmed sales order and launch the *Down Payment* flow provided by `ics_dp_request` to create a `so.downpayment` record with `Payment Type` set to `Booking Fee`.
- When clicking *Register Payment*, the form pre-fills `Destination Account` with the configured booking fee account; the system blocks confirmation if the account is missing.
- Cashiers can still change journals or payment methods—the module re-evaluates the destination account on each change to keep it aligned with the payment type.
- Posted journal entries for booking fee down payments will use the configured account without manual adjustments.
