==============================
ics_warranty_master_sync_ce
==============================

Short Description
=================

This module integrates Odoo with an external ATPM (Agen Tunggal Pemegang Merek) system to synchronize warranty master data. It receives warranty groups and components from the ATPM via a dedicated API endpoint and updates the corresponding records in Odoo.

The main workflow is as follows:

1.  **API Endpoint**: The module exposes a webhook endpoint (`/api/warranty/new`) that listens for incoming warranty data from the ATPM.
2.  **Data Reception**: When the ATPM sends a POST request with warranty data (groups and components), the module validates the payload and signature.
3.  **Queueing**: The incoming data is placed in a synchronization queue (`warranty.sync.queue`) for reliable processing.
4.  **Cron-based Processing**: A cron job (`ir_cron_warranty_sync_queue_dispatcher`) runs periodically to process the queued items.
5.  **Data Synchronization**: For each queued item, the module creates or updates `warranty.group` and `warranty.component` records in Odoo, mapping the ATPM's external IDs to the internal records.

This ensures that Odoo's warranty master data is kept up-to-date with the central ATPM system.

.. contents::
   :local:

Configuration
=============

To use this module, you need to configure the following settings:

1.  **Activate Developer Mode**: Go to `Settings > General Settings > Activate the developer mode`.
2.  **Navigate to Technical Settings**: Go to `Settings > Technical > System Parameters`.
3.  **Configure System Parameters**: Set the following system parameters:
    *   `ics.dms.base_url.global`: The base URL of the DMS instance.
    *   `ics.dms.api_key.outbound.global`: The secret key for outbound API requests.
    *   `ics.dms.peer.login`: The peer login for the DMS instance.
4.  **Activate the Cron Job**:
    *   Go to `Settings > Technical > Scheduled Actions`.
    *   Search for `Warranty Sync Queue Dispatcher`.
    *   Activate the cron job if it is not already active.

Usage
=====

The module operates automatically in the background. Once configured, it will listen for incoming warranty data and synchronize it.

To monitor the synchronization process, you can do the following:

1.  **View the Synchronization Queue**:
    *   Go to `Warranty > Warranty Sync Queue`.
    *   This view shows the status of all synchronization jobs, including pending, processing, done, and failed jobs.
2.  **Check Warranty Master Data**:
    *   Go to `Warranty > Warranty Groups` and `Warranty > Warranty Components`.
    *   You can see the `ATPM External ID` and `ATPM ID` fields, which are populated by the synchronization process.
