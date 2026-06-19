===========================
ICS DMS Access Control
===========================

Short Description
-----------------
Adds role-based access control for DMS integration by extending Users with a DMS role selector that automatically manages security groups.

Configuration
-------------
1. Install module ics_dms_access_control
2. Open Settings → Users
3. Set DMS Integration role:
    - Administrator
    - User
Groups will be assigned automatically based on the selected role.

Usage
-----
Change the DMS Integration role on a user.

The system will:
Remove existing DMS groups
Assign the correct DMS group automatically
No manual group management is required.

Supported Models
----------------
res.users
