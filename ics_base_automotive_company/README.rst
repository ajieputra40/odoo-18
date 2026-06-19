ICS Base Automotive Company
===========================

Short Description
-----------------
Direct use: company administrators open each company record and classify it via the new `company_type` selection (Odoo Default, Dealer/Sparepart/After Sales, ATPM, Assembly) so that downstream automotive modules can tailor behavior per company profile. Indirect use: functional consultants and automated rules reference the stored company type to decide which sales, purchasing, or after-sales features to enable, filter, or enforce.

The module extends `res.company` with the `company_type` field, surfaces it on the company form, and requires a value at all times. The typical workflow is to edit the company profile, pick the appropriate type, and rely on attached modules to react to the classification when processing records such as sales orders, repair requests, or stock movements.

.. contents::
   :local:

Configuration
-------------
1. Install this module alongside its dependency `base` (already present in every Odoo database).
2. Activate Developer Mode if you need to expose otherwise hidden company configuration menus.
3. Navigate to `Settings → Users & Companies → Companies`, select the target company, and click *Edit*.
4. Choose the relevant option in `Company Type`, then save. Repeat for every active company so integrations receive consistent data.

Usage
-----
- Access `Settings → Users & Companies → Companies` to review company records; the new *Company Type* field appears just under the company partner link.
- Use search filters or list views to audit which companies are tagged for Dealer vs ATPM vs Assembly operations.
- Downstream automotive modules can use the field in record rules, automated actions, or domain filters—for example to restrict certain menus to dealer-type companies or set defaults based on `company_type` in `res.config.settings`.
- When cloning a database or creating a new company, revisit the field so processes depending on the classification (pricing, purchase flows, document templates) behave as expected.
