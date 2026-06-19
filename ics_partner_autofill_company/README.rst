============================
ICS Partner Autofill Company
============================

Short Description
-----------------

This module enhances contact management in Odoo by simplifying company assignments and enforcing user-specific company restrictions.

Directly, it autofills the "Company" field when creating a new contact, using the user's active company as the default. This streamlines data entry and ensures that new contacts are correctly associated with a company from the start.

Indirectly, the module improves data integrity by preventing users from assigning contacts to companies they are not authorized to access. It validates company assignments against the user's "Allowed Companies" list, raising an error if a violation occurs.

The main workflow is as follows:
1. A user creates a new contact.
2. The "Company" field is automatically populated with the user's primary active company.
3. The user fills in the remaining contact details and saves the record.
4. If the user attempts to change the company to one outside their allowed list, the system will block the action.

This process ensures that all contacts are properly associated with a valid company, and that users can only manage contacts within their designated scope.

.. contents::
    :local:

Configuration
-------------

No special configuration is required for this module to be operative. The user only needs to ensure that the following configurations are set:

1. **Install the Module**:
   - As a user with administrative rights, navigate to the "Apps" menu.
   - Search for "ICS Partner Autofill Company" and click "Install".

2. **Set User's Allowed Companies**:
   - Go to `Settings > Users & Companies > Users`.
   - Select a user to configure.
   - In the "Access Rights" tab, under "Multi Companies", add the companies the user is allowed to access in the "Allowed Companies" field.

Usage
-----

Once the module is installed, its functionality is automatically integrated into the contact creation and editing process.

- **Creating a New Contact**:
  - Navigate to the "Contacts" menu and click "New".
  - The "Company" field will be pre-filled and read-only.

- **Editing a Contact**:
  - The "Company" field will be visible but not editable, ensuring that the contact remains within the user's allowed companies.

- **Error Handling**:
  - If a user attempts to create or move a contact to a company for which they do not have access rights, an error message will be displayed, preventing the operation from completing.
