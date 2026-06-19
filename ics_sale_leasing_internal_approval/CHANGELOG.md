# Changelog
## 18.0.1.0.2 28/08/2025
- remove leasing_account_ids
- add compute method for leasing_account_id

## 18.0.1.0.1 26/08/2025
- introduce leasing_account_ids field with computed values based on leasing request states
- update view to display leasing_account_ids with many2many_tags widget
- assign SPK number when state changes to 'internal_approved' and order lacks SPK number
