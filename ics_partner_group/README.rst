
Partner Group
=============

Short Description
-----------------

This module enhances Odoo's contact management by introducing a "Partner Group" system. This allows for more granular control over partner (contact) visibility and organization.

The primary purpose is to categorize partners into specific groups, such as "Sales" or "Purchase," and then control which users can see which groups. This is useful for companies that have different teams managing different types of partners.

**Direct Use Case:**

A user with appropriate permissions can create and manage Partner Groups. They can then assign partners to these groups.

**Indirect Use Case:**

The module restricts the visibility of partners based on the user's assigned Partner Groups. For example, a user in the "Sales" group will only see partners in "Sales" Partner Groups.

**Workflow:**

1.  A user with administrative rights defines Partner Groups (e.g., "Wholesale Customers," "European Suppliers").
2.  When creating or editing a partner (contact), a user assigns them to a relevant Partner Group.
3.  Other users are assigned to one or more Partner Groups in their user settings.
4.  When these users access the Contacts module, they will only see partners belonging to the groups they are allowed to see.

**Records and Fields:**

*   **Partner Group Record:**
    *   **Name:** The name of the group (e.g., "Key Accounts").
    *   **Type:** "Sales & Purchase," "Sales," or "Purchase." This is used for broad categorization.
    *   **Company:** The companies for which this group is active.
*   **Partner (Contact) Record:**
    *   **Partner Group:** A field to assign the partner to a group.
*   **User Record:**
    *   **Allowed Partner Group:** A field to assign which partner groups the user is allowed to see.

.. contents::
   :local:

Configuration
-------------

1.  **Install the Module:** Install the "Partner Group" module.
2.  **Create Partner Groups:**
    *   Navigate to **Contacts > Configuration > Partner Group**.
    *   Create new groups by specifying a **Name**, **Type**, and optionally, associated **Companies**.
3.  **Assign Users to Groups:**
    *   Go to **Settings > Users & Companies > Users**.
    *   Select a user.
    *   Under the "Access Rights" tab, you will find the "Allowed Partner Group" field.
    *   Assign the user to one or more partner groups.
    *   There are also two user groups that can be assigned to users: "Partner Group Sales" and "Partner Group Purchase". These groups will determine the available partner groups in the user settings.

Usage
-----

**Assigning a Partner to a Group:**

1.  Go to the **Contacts** module.
2.  Create a new partner or open an existing one.
3.  In the partner form, you will see a "Partner Group" field.
4.  Select the appropriate group for the partner. The available groups will be filtered based on your own user permissions.

**Viewing Partners:**

*   When you open the **Contacts** module, you will only see partners that belong to the Partner Groups you are assigned to.
*   You can use the standard Odoo filters and search functionality to further refine the list of partners.
