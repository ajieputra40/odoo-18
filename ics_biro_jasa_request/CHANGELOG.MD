# Changelog
## 18.0.0.0 28/10/2025
- add setting for Biro Jasa product
- add table for Biro Jasa request
- Each SO with SPK in it will create Biro Jasa Request
- Biro Jasa Request will trigger purchase request, multiple biro jasa request might be handled with a single PR
- PR will trigger PO
- Biro Jasa Request status will follow the process of PR and PO
- When biro jasa request submitted, state will change to waiting pr
- when pr request for approval will change state to PR
- Then PR will create PO and state change to waiting PO
- When PO is confirmed state change to done
- SO triggered biro jasa request has information about biro jasa request, vendor and biro jasa status
- When PR or PO create, automatically store its info in biro jasa request