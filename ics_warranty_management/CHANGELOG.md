Change Log
==========
Version 18.0.1.2 (25/09/2025)
- Add odometer tracking to warranty management.
- Warranties can now be defined by an odometer limit (in KM) in addition to a time duration.
- Users are required to enter the current odometer reading when making a warranty claim.
- The odometer reading is stored on the repair order.

Version 18.0.1.1 (19/09/2025)
- Move warranty duration control from products to warranty components
- Compute claim end dates from component duration and warranty start date
- Expose warranty timing fields on claim requests and simplify customer warranty end-date calculation

Version 18.0.1.0 (15/09/2025)
- Add stock_move model integration to manage warranty-related stock moves
- Implement methods to handle warranty checks and state transitions
- Update warranty_claim_request model with new states and functionalities
- Enhance repair_order model with actions for warranty processing
- Modify XML views for improved warranty claim management and UI feedback

Version 18.0.0.3 (15/09/2025)
- add `end_date` field to `WarrantyClaimRequest` model for better tracking
- update associated views to include the new `end_date` field

Version 18.0.0.2 (15/09/2025)
- use product-specific warranty duration instead of group duration
- remove unused duration_months field from warranty_group model

Version 18.0.0.1 (28/08/2025)
- Enhance warranty management: add stock picking integration, update customer warranty states, and improve sale order warranty handling

Version 18.0.0.0 (25/08/2025)
------------------------------
* Initial release for version 18