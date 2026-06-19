ICS Custom Repair Technician
============================

Short Description
-----------------
Direct use: service advisors plan repair orders and assign one or more technicians through the new many-to-many field before confirming. Indirect use: technicians consult their workload via the dedicated Technician menu and calendar filtered to orders in progress or just completed.

The module adds `technician_ids` on `repair.order`, enforces at least one technician on validation, introduces two security groups (Own vs All visibility), and provides an action/menu tailored to technician monitoring.

.. contents::
   :local:

Configuration
-------------
1. Install the module on top of the standard `repair` application.
2. Assign users to either `Technician (Own)` or `Technician (All)` groups so they can access the new menus and, if needed, see assignments beyond their own.
3. Review existing repair order forms to ensure the *Technician* tag field is visible (it appears next to Responsible) and add default technicians if your workflow requires it.

Usage
-----
- Create or open a repair order via `Repairs → Orders`, add the relevant technicians with the tag widget, and confirm; the system blocks confirmation until at least one technician is set.
- Technicians and coordinators can open `Repairs → Orders → Technician` to view active and historical assignments in list, form, kanban, calendar, pivot, or graph views.
- Use the calendar view to schedule workloads by drag-and-drop, with colors based on technicians, and rely on chatter to keep a log of technician activities per order.
