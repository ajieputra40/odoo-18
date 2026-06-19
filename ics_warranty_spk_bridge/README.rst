Warranty/SPK Bridge
===================

Short Description
-----------------
This module connects ICS Warranty Management with Surat Pesanan Kendaraan so repair orders generated from warranty claims automatically drive the SPK order type. Dealers gain unified visibility when warranty-driven repairs happen, and warranty teams can confirm the originating SPK order is flagged accordingly. Typical workflows start from a warranty claim that spawns a repair order; once linked, the sale order reflects the `repair` order type for downstream approvals and reporting.

Table of Contents
-----------------
.. contents::
   :local:

Configuration
-------------
1. Install *ICS Warranty Management* and *ICS Surat Pesanan Kendaraan*.
2. Update the apps list and install *Warranty/SPK Bridge* from the Apps menu.
3. Verify the bridge module is active by checking the installed modules list.

Usage
-----
1. Open any sale order that has related repair orders created from warranty claims.
2. Observe the `Order Type` field switch to `Repair` when at least one linked repair references a warranty claim.
3. Continue standard SPK approval or reporting steps with the updated order type context.
