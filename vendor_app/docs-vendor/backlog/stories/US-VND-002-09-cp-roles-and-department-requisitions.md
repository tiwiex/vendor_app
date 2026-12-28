# US-VND-002-09: Manage C&P roles and department requisitions

## Header

- Story ID: `US-VND-002-09`
- Title: Manage C&P roles and department requisitions
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** C&P administrator, **I want** granular C&P roles and department-scoped requisition access **so that** employees can raise requisitions without seeing another department's requests or receiving procurement-officer powers.

## Traceability

- Requirements: `CP-S1-01`, `CP-X02`
- Priority: Must
- Dependencies: `US-VND-002-08`, `US-VND-003-04`
- Planned branch: `story/us-vnd-002-09-cp-roles-and-department-requisitions`
- Planned build note: [2026-12-27-us-vnd-002-09-cp-roles-and-department-requisitions.md](../../build-logs/2026-12-27-us-vnd-002-09-cp-roles-and-department-requisitions.md)

## Notes and scope

- In scope:
  - C&P-prefixed roles with Vendor Settings enable/disable management
  - department stored on each requisition
  - `C&P Requisition` users see only their department's requisitions
  - `C&P Admin` sees and manages procurement across departments
- Out of scope:
  - changing Ingentia Console finance or accounts roles
  - inventing missing employee dates of birth
- Assumptions:
  - requester department comes from the linked Employee record
  - existing Vendor roles remain as aliases during the change

## Acceptance criteria

1. Given Vendor Settings is opened, when an administrator reviews User Role Access, then C&P Admin, C&P Requisition, and the other C&P roles can be enabled or disabled per user.
2. Given a user has `C&P Requisition` and a department, when they open requisitions, then they see only requisitions for that department.
3. Given a user has `C&P Admin`, when they open requisitions, then they can see requisitions across departments.
4. Given a `C&P Requisition` user opens C&P Console, when the console loads, then supplier permission errors are not shown.

## Verification plan

- Local checks:
  - role setup, department field, and permission helpers
- Automated tests:
  - `vendor_app.tests.test_cp_roles_and_department_requisitions`
- Manual review or demo:
  - Finance & Accounts employees and one C&P Admin user on the development site
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - new C&P roles
  - Material Request department field
  - development-site department and employee records

## Completion evidence

- Pull request: https://github.com/tiwiex/vendor_app/pull/2
- Verification summary: Vendor Settings showed the C&P role matrix, including C&P Admin, C&P Requisition, and the remaining C&P roles on the row form. Adaora saw only `REQ-2026-00001` and Dashboard/Requisition. `vendor.cp@ingentia.test` saw requisitions across departments and the full C&P Console. Adaora's console showed no supplier permission message.
