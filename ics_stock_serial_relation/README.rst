ICS Stock Serial Relation
=========================

Short Description
-----------------
This module lets inventory teams maintain parent-child hierarchies between serial numbers and automatically exposes the related children on helpdesk tickets. Direct users can set a parent serial number on each lot, while helpdesk agents indirectly see the resulting child serials to diagnose linked cases faster. The typical workflow starts in the Lot/Serial Number form, where a user assigns a parent lot; the system then aggregates all child lots and surfaces them inside the corresponding helpdesk ticket, keeping repair and warranty processes coordinated.

Table of Contents
-----------------
.. contents::
   :local:

Configuration
-------------
1. Ensure the dependent modules `stock` and `ics_helpdesk_repair_community` are installed and updated.
2. Install **ICS Stock Serial Relation** from the Apps menu.
3. Grant access to the Lot/Serial Number form to the inventory team so they can reference parent serial numbers.

Usage
-----
1. Navigate to *Inventory → Products → Lots/Serial Numbers*, open a serial record, and set its **Parent Serial Number** (the module auto-computes the invisible child list).
2. Open the related helpdesk ticket in *Helpdesk → Tickets*; the **Child Serial Numbers** field displays all child lots linked to the selected serial, ready for review or filtering while managing repairs.

