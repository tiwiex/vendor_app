# Build Log: Manage vendor test users and portal or console access

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Author | Cursor agent session |
| Story | `US-VND-003-04` |
| Epic | `EPIC-VND-003` |
| Requirements | `CP-X01`, `CP-X02`, `CP-X04`, `CP-X07` |
| Branch | `story/us-vnd-002-07-console-watch-and-requisition-naming` |
| Pull request | Not opened |
| Status | In progress |

## Intended outcome

Administrators should manage supplier portal users and C&P console users from Vendor Settings, and the lost vendor test accounts should be restorable.

## Starting context

The development site still had many real supplier portal users, but Vendor User Role Access was empty and only three users held vendor C&P roles. The pre-migrate backup from this morning already lacked dedicated vendor test accounts. FIELDTEST CONTROL LTD existed without an email or portal user.

## Plan

1. Confirm which portal and C&P users remain.
2. Extend Vendor Settings with an Ingentia-style access summary, portal review, and test-user restore.
3. Restore the test users on the development site and verify Vendor Settings plus sign-in.

## Story context

- Story title: Manage vendor test users and portal or console access
- Acceptance criteria:
  1. Vendor Settings shows console users, role assignments, and supplier portal links.
  2. Restore Vendor Test Users recreates supplier portal users and C&P console users.
  3. A restored supplier test user is a Website User linked to a test supplier.
  4. A restored C&P test user has the assigned vendor console role.
- Definition of Done checks: focused unit tests, development-site migrate, restore, browser review, build log.

## Work performed

Dedicated vendor test users were not found on `dev-ingentia.erpnow.com.ng` or in `/tmp/ingentia-dev-backups/dev-ingentia-pre-rfq-absorb-20261227.sql`. Vendor Settings was extended with Console Access summary, Supplier Portal Access, and Test Users tabs. Restore creates a documented roster and asks for a password at runtime.

The development site was migrated, the web workers were restarted so the new methods loaded, and restore created 9 test users. `vendor.cp@ingentia.test` opened C&P Console. `supplier.a@ingentia.test` opened `/rfqs` as Vendor Test Supplier A.

### Commands and observations

```text
$ python -m unittest vendor_app.tests.test_vendor_settings_access vendor_app.tests.test_console_watch_and_requisition vendor_app.tests.test_rfq_opening
13 tests passed

$ bench --site dev-ingentia.erpnow.com.ng migrate
Vendor Settings fields for access summary, supplier portal access, and test users were present after migrate

$ bench --site dev-ingentia.erpnow.com.ng execute ...restore_vendor_test_users
created 9 users; Vendor User Role Access then listed 16 console users
```

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Restore a documented `@ingentia.test` roster | Recreate unknown historical emails | The original dedicated test users were already gone from the site and the morning backup |
| Ask for the password at restore time | Store a default password in code | Test credentials should stay out of source control |
| Keep restore explicit | Create test users in a migrate patch | Production and other sites should not receive test accounts automatically |

## Problems, failed approaches, and recovery

The first Vendor Settings browser load called the new portal method before the preloaded web workers had the new Python module. Restarting `frappe-bench-dev-frappe-web` loaded the methods, and the Supplier Portal Access tab then rendered.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-X02`, `CP-X04` | Vendor Settings showed Console Access, Supplier Portal Access, and Test Users; access summary listed restored console users | Pass |
| AC 2 / `CP-X07` | Restore created 7 C&P users and 2 supplier users; passwords checked locally | Pass |
| AC 3 / `CP-X01` | `supplier.a@ingentia.test` signed in and opened `/rfqs` for Vendor Test Supplier A | Pass |
| AC 4 / `CP-X02` | `vendor.cp@ingentia.test` signed in and opened `/app/cp-console` | Pass |
| Unit tests | `test_vendor_settings_access` passed as part of the 13-test run | Pass |

## Material changes

- `vendor_app/vendor_app/doctype/vendor_settings/vendor_settings.json`: access summary, supplier portal, and test-user tabs.
- `vendor_app/vendor_app/doctype/vendor_settings/vendor_settings.py`: access summary, portal review, and restore helpers.
- `vendor_app/vendor_app/doctype/vendor_settings/vendor_settings.js`: Ingentia-style access summary and restore prompt.
- `vendor_app/tests/test_vendor_settings_access.py`: settings and roster checks.

## Deviations and remaining risks

- The original dedicated vendor test emails could not be recovered, so a new documented roster was created.
- Restore enables console user switching so switch-user testing can run.
- 363 active suppliers still have no portal user; restore does not bulk-create those accounts.
- Live and production sites were not changed.
- The browser session is currently signed in as `supplier.a@ingentia.test`.

## Lessons learned

A settings page can look updated from DocType JSON and form JS while preloaded workers still serve the previous Python methods. After adding whitelisted settings methods, restart the web workers before browser review.

## Next action

Commit the Vendor App work, open a pull request, and merge it to remote `develop` when requested. Related story: [US-VND-003-04](../backlog/stories/US-VND-003-04-vendor-settings-and-test-user-access.md).

## Correction history

None.
