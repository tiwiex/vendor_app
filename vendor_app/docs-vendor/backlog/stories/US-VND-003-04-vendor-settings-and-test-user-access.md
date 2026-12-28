# US-VND-003-04: Manage vendor test users and portal or console access

## Header

- Story ID: `US-VND-003-04`
- Title: Manage vendor test users and portal or console access
- Epic: `EPIC-VND-003`
- State: In progress

## Story statement

**As a** C&P administrator, **I want** Vendor Settings to restore and manage supplier portal users and C&P console users **so that** vendor testing can continue after the original test accounts were lost.

## Traceability

- Requirements: `CP-X01`, `CP-X02`, `CP-X04`, `CP-X07`
- Priority: Must
- Dependencies: `US-VND-003-01`
- Planned branch: `story/us-vnd-002-07-console-watch-and-requisition-naming`
- Planned build note: [2026-12-27-us-vnd-003-04-vendor-settings-and-test-users.md](../../build-logs/2026-12-27-us-vnd-003-04-vendor-settings-and-test-users.md)

## Notes and scope

- In scope:
  - Vendor Settings access summary, user-role sync, and supplier portal access review
  - restore a documented set of supplier portal users and C&P console users
  - keep passwords out of source control
- Out of scope:
  - bulk-creating portal users for every supplier without an email
  - changing production user accounts
- Assumptions:
  - the original dedicated vendor test users are no longer on the development site
  - administrators enter a test password at restore time

## Acceptance criteria

1. Given Vendor Settings is opened, when an administrator reviews access, then console users, role assignments, and supplier portal links are visible.
2. Given the dedicated vendor test users are missing, when Restore Vendor Test Users is run with a password, then supplier portal users and C&P console users exist and can sign in.
3. Given a restored supplier test user, when that user signs in, then the account is a Website User linked to a test supplier.
4. Given a restored C&P test user, when that user signs in, then the account has the assigned vendor console role.

## Verification plan

- Local checks:
  - Vendor Settings fields and restore helpers
- Automated tests:
  - `vendor_app.tests.test_vendor_settings_access`
- Manual review or demo:
  - restore the test users on the development site and open Vendor Settings
- Documentation updates:
  - epic link
  - story file
  - build log
- Data or migration impact:
  - Vendor Settings DocType fields
  - development-site test users and suppliers created only when restore is run

## Completion evidence

- Pull request: https://github.com/tiwiex/vendor_app/pull/1
- Verification summary: Restore created the documented test users. Vendor Settings showed the new access tabs. `vendor.cp@ingentia.test` opened C&P Console and `supplier.a@ingentia.test` opened the supplier RFQ portal.
- Follow-up work: Stop Vendor Settings from auto-refreshing after the console-user sync. Recovering the original lost test emails is no longer possible from the available backup.
