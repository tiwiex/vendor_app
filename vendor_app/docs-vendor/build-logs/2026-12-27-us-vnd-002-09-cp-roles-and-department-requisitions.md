# Build Log: Manage C&P roles and department requisitions

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Author | Cursor agent session |
| Story | `US-VND-002-09` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-S1-01`, `CP-X02` |
| Branch | `story/us-vnd-002-09-cp-roles-and-department-requisitions` |
| Pull request | https://github.com/tiwiex/vendor_app/pull/2 |
| Status | In progress |

## Intended outcome

Employees can be given or refused requisition access from Vendor Settings. Requesters see only their department's requisitions. A separate C&P Admin can manage procurement across departments.

## Starting context

Adaora Oyeocha opened C&P Console after a user switch and could see Administrator requisitions. She also received "You do not have permission to view suppliers." Her account has Purchase User and Stock Manager, which currently read every Material Request. Material Request had no department field. The only Department record was All Departments. Chris and Gift had finance users but no Employee records.

The current branch also still carries the uncommitted Vendor Settings refresh-loop fix from `US-VND-003-04`.

## Plan

1. Add C&P-prefixed roles and Vendor Settings management for those roles.
2. Store department on requisitions and restrict `C&P Requisition` users to that department.
3. Create Finance & Accounts, link Adaora, Chris, and Gift, and give one other user C&P Admin.
4. Verify Vendor Settings, department scoping, and the console supplier-permission message.

## Story context

- Story title: Manage C&P roles and department requisitions
- Acceptance criteria: granular C&P role management, department-only requester visibility, C&P Admin cross-department visibility, and no supplier permission popup for requesters.
- Definition of Done checks: focused unit tests, development-site records, and browser review.

## Work performed

Created C&P roles and mapped the older Vendor roles as aliases. Vendor Settings User Role Access now manages C&P Admin, C&P Requisition, C&P Approver, C&P Officer, C&P Evaluator, C&P Committee, C&P Unsealer, C&P Switcher, and C&P Registration Approver.

Material Request now stores Department. `C&P Requisition` users are limited to their employee department. C&P Admin, C&P Officer, and C&P Approver keep cross-department visibility. Console supplier loading is skipped when the user cannot view suppliers. Purchase User no longer opens C&P Console RFQ, requisition, or purchase-order views.

On `dev-ingentia.erpnow.com.ng`, created Department `Finance & Accounts - IJV`, updated Adaora, created employees for Christopher Idegwu and Gift Uduagele, assigned `C&P Requisition` to those three users, and assigned `C&P Admin` to `vendor.cp@ingentia.test`. Chris and Gift had no gender or date of birth on their user records, so those employee fields were left empty.

A draft requisition `REQ-2026-00001` was created as Adaora for verification. It remains on the development site.

Console pending-requisition counts now use `frappe.get_list`, so department permission filters apply to the badge as well as the list. Source Items now follows RFQ permission. C&P Console user switching uses `C&P Switcher` rather than `Ingentia User Switcher`. Adaora's dashboard shows the requisition card only.

### Commands and observations

```text
$ bench --site dev-ingentia.erpnow.com.ng migrate
C&P roles and Material Request department field created

$ python -m unittest vendor_app.tests.test_cp_roles_and_department_requisitions vendor_app.tests.test_vendor_settings_access
Ran 6 tests: OK

Adaora console data: requisitions ['REQ-2026-00001'], pending 0 / 0, views dashboard and requisitions, can_switch_user False
vendor.cp console data: requisitions ['REQ-2026-00001', 'MAT-MR-2026-00002', 'MAT-MR-2026-00001']
```

Browser review on `https://dev-ingentia.erpnow.com.ng`:
- Impersonating Adaora, C&P Console showed Dashboard and Requisition only, one row `REQ-2026-00001`, no Source Items, no Switch User, and no supplier permission message. Dashboard showed only Requisition Approvals.
- Logged in as `vendor.cp@ingentia.test`, C&P Console listed `REQ-2026-00001`, `MAT-MR-2026-00002`, and `MAT-MR-2026-00001`. Vendor Settings Console Access showed C&P Admin and C&P Officer ticked for that user, C&P Requisition ticked for Adaora, Chris, and Gift, and the row form listed all nine C&P roles.

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Use readable role names `C&P Admin` and `C&P Requisition` | Lowercase hyphenated names such as `c&p-admin` | Existing desk roles already use readable C&P names |
| Keep old Vendor roles as aliases | Delete the old roles immediately | Current test users and patches still refer to the old names |
| Leave unknown employee gender and date of birth empty | Invent placeholder personal data | Those values are not on the user records |
| Give C&P Admin to `vendor.cp@ingentia.test` | Create a new named staff admin | That account was already the procurement console test user |

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-X02` | Vendor Settings Console Access showed C&P role checkboxes. Adaora, Chris, and Gift had C&P Requisition ticked. `vendor.cp@ingentia.test` had C&P Admin and C&P Officer ticked and opened Vendor Settings. The row form listed all nine C&P roles | Pass |
| AC 2 / `CP-S1-01` | Adaora's Requisition view showed only `REQ-2026-00001` and not the Administrator `MAT-MR` records | Pass |
| AC 3 / `CP-S1-01` | `vendor.cp@ingentia.test` listed `REQ-2026-00001`, `MAT-MR-2026-00002`, and `MAT-MR-2026-00001` | Pass |
| AC 4 / `CP-X02` | Adaora's C&P Console showed Dashboard and Requisition only. No supplier permission message appeared | Pass |

## Material changes

- `vendor_app/utils/cp_roles.py`: C&P role names and legacy aliases.
- `vendor_app/utils/requisition_access.py`: department assignment and requester visibility.
- `vendor_app/patches/setup_cp_roles_and_department_requisitions.py`: roles, permissions, and console matrix updates.
- `vendor_app/vendor_app/doctype/vendor_settings/`: granular C&P role management.
- `vendor_app/api/console.py`: C&P role console access, supplier-load guard, permission-aware pending counts, and C&P Switcher-only console switching.
- `vendor_app/vendor_app/page/cp_console/cp_console.js`: Source Items follows RFQ permission; requester dashboard hides RFQ and opening panels.

## Deviations and remaining risks

- Chris and Gift employee records have no gender or date of birth.
- Existing Administrator requisitions have no department, so requesters cannot see them.
- Adaora, Chris, and Gift still hold Purchase User and Stock Manager from earlier finance setup. C&P Console no longer uses Purchase User for requisition, RFQ, or purchase-order views.
- The work is on the development site only. It is not committed.

## Next action

Review the C&P role matrix with the business, then commit if requested.

## Correction history

None.
