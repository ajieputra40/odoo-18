# PMT – HR Kontrak Workflow

- Manual trigger from Employee form + auto trigger H-X days before `hr.employee.x_contract_end_date`.
- Routing:
  - COGS → L1 → L2 → IR
  - SG&A → L1 → L2 → HOD → IR
- Special case: if L2 is Ooi Chee Hoong (x_nik_karyawan 1320664) and employee is **not** in Senior Manager group, use L1 as L2.
- SLA activities: 7 days per step.
- IR finalize enqueues API payload (queue model included; wire actual HTTP call as needed).