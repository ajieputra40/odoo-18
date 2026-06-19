ATPM Warranty Lot Checker

This addon automatically marks Lot / Serial Numbers as “ATPM Warranty – Void” when they originate from a Purchase Order with ATPM Warranty enabled.

It helps prevent incorrect usage of ATPM warranty units and provides clear visual indicators at the Lot level.

Key Features
- Automatic Purchase Order Detection

- Checks all stock.move.line records related to a Lot

- Detects associated Purchase Orders

- ATPM Warranty Status on Lot

- Automatically set to Void if any related PO has ATPM Warranty enabled

- Displayed as a badge widget

- Read-only and system-controlled

Dependencies
This module depends on the following addons:
stock
purchase
ics_dms_atpm_warranty_po
(must provide the field atpm_warranty on purchase.order)