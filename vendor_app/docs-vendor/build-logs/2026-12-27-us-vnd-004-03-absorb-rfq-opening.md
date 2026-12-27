# Build Log: Absorb RFQ opening into Vendor App

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Author | Cursor agent session |
| Story | `US-VND-004-03` |
| Epic | `EPIC-VND-004` |
| Requirements | `CP-X05`, `CP-X02`, `CP-X08` |
| Branch | `story/us-vnd-002-07-console-watch-and-requisition-naming` |
| Pull request | Not opened |
| Status | In progress |

## Intended outcome

Move committee opening, sealing, and bid-status controls from `rfq_opening_process` into `vendor_app` so the Ingentia development site can run the full RFQ workflow from one app.

## Starting context

Vendor App already owned the portal, console, and technical evaluation, but still called `rfq_opening_process` for opening. The Ingentia development sites had Vendor App installed and did not have `rfq_opening_process` installed. The local opening app also contained uncommitted two-stage opening work.

The Ingentia development site used for this merge is `dev-ingentia.erpnow.com.ng`. `dev.ingentia.erpnow.com.ng` was migrated first during the same change.

## Plan

1. Commit the existing Vendor App and RFQ opening work.
2. Copy the opening DocTypes, fields, hooks, and scripts into Vendor App.
3. Retarget console and evaluation calls, merge the RFQ list scripts, and migrate the development site.
4. Record verification in this log.

## Story context

- Story title: Absorb RFQ opening into Vendor App
- Acceptance criteria:
  1. Committee, RFQ Opening Settings, and RFQ closing fields exist without `rfq_opening_process`.
  2. Sealed Supplier Quotations stay hidden from non-Administrator users until commercial opening.
  3. Commercial opening still waits for approved technical evaluation.
  4. The RFQ list keeps both Send for Evaluation and bid-status pills.
- Definition of Done checks: focused unit tests, development-site migrate, hook and asset review, build log, and later desk review once a login session is available.

## Work performed

The existing Vendor App and RFQ opening work was committed first. Opening DocTypes, custom fields, print format, minutes templates, patches, and desk scripts were then copied into Vendor App and retargeted away from `rfq_opening_process`. Console, evaluation, and commercial-open guards now call the Vendor App opening module. The RFQ list script keeps both Send for Evaluation and bid-status pills.

A follow-up patch keeps `Technical Failed` on Supplier Quotation `submission_status` after two-stage opening options are applied. The leftover Vendor App unseal and commercial-open error messages now name Vendor App.

`dev.ingentia.erpnow.com.ng` and `dev-ingentia.erpnow.com.ng` were migrated. Web workers were restarted and caches cleared. Opening JavaScript assets returned HTTP 200 from the development site.

### Commands and observations

```text
$ git commit  # freeze existing work
rfq_opening_process 4639abe on ingentia/two-stage-bid-opening
vendor_app 6426ad5 and be34d54 on fix/vendor-requirement-migration-order
ingentia_app ec2f749 on docs/phase-1-as-is-scope-of-work

$ python -m unittest vendor_app.tests.test_rfq_opening
Ran 7 tests: OK

$ bench --site dev.ingentia.erpnow.com.ng migrate
Completed. Committee DocTypes, RFQ closing fields, and Technical Failed status options present.

$ bench --site dev-ingentia.erpnow.com.ng migrate
Completed. Installed apps remain frappe, erpnext, hrms, vendor_app, ingentia_app, insights.
Committee, Committee Member, Committee Note, User Signature, and RFQ Opening Settings exist under Vendor App.
RFQ has closing_date, closing_time, committee, minimum_expected_quotes default 2, and bid_opening_notification_sent.
Supplier Quotation submission_status options are Pending, Technical Opened, Technical Failed, Open, Cancelled.
Print Format Commitee Note exists. One Committee record exists: Technical Bid Final Approval Committee.
The site currently has 0 RFQs and 0 Supplier Quotations.

$ bench --site test-dev.ingentia.erpnow.com.ng migrate
Vendor opening patches ran, then migrate stopped on ingentia_app.patches.setup_ingentia_admin_console
because a document was locked. vendor_app customizations were then synced separately.
Committee and the opening custom fields now exist on that site. The Ingentia admin-console patch remains pending.
```

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Keep DocType and field names from the opening app | Rename Committee or submission_status | Existing Vendor App evaluation and console code already uses those names |
| Register both RFQ form scripts | Merge opening into the existing RFQ form file | Opening buttons stay isolated while evaluation actions remain on the Vendor App form script |
| Merge RFQ list actions into one list script | Keep two list scripts | Frappe list settings from a later assignment would otherwise hide Send for Evaluation or the bid-status pills |
| Add `ensure_technical_failed_submission_status` | Rely only on the earlier evaluation patch | Two-stage opening rewrites status options, and a previously applied evaluation patch would not run again |
| Leave `rfq_opening_process` installed on sites that still have it | Uninstall during this merge | Uninstall is out of scope until a data migration is planned |

## Problems, failed approaches, and recovery

The first development-site migrate left Supplier Quotation status options without `Technical Failed`, because two-stage opening rewrote the options after the earlier evaluation patch had already been logged. The custom JSON, two-stage patch, and a new follow-up patch now keep that option.

`bench backup` on `dev-ingentia.erpnow.com.ng` failed because older recovery folders in the site backups directory cannot be deleted as files. A MariaDB dump was taken instead before migrate.

`test-dev.ingentia.erpnow.com.ng` migrate stopped on a locked Ingentia Admin Role Profile. Opening DocTypes and custom fields were recovered by the patches that had already run and by a later Vendor App customization sync. The remaining Ingentia admin-console patch still needs a later migrate.

Desk pages redirected to Frappe login, so Committee, RFQ, and C&P Console screens were not exercised in the browser.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-X05` | Migrate on `dev-ingentia.erpnow.com.ng` and `dev.ingentia.erpnow.com.ng`; Committee and RFQ Opening Settings exist; `rfq_opening_process` is not installed | Pass |
| AC 2 / `CP-X05` | `vendor_app.tests.test_rfq_opening` covers permission query, sealed read denial, and Administrator bypass. Live site has 0 Supplier Quotations, and desk login was unavailable | Partial |
| AC 3 / `CP-X05` | Commercial-open override still calls `apply_approved_results_for_commercial_opening`. No closed RFQ exists on the development site to run the committee path | Partial |
| AC 4 / `CP-X02`, `CP-X08` | Live `request_for_quotation_list.js` contains Send for Evaluation and `get_rfq_bid_opening_statuses`. Desk list was not opened | Partial |
| Hook load | Site hooks include RFQ form scripts, ToDo script, Supplier Quotation permissions, create-quotation override, commercial-open override, and the 5-minute committee notification | Pass |
| Unit tests | 7 tests passed | Pass |
| Browser desk review | `/app/committee`, `/app/request-for-quotation`, and `/app/cp-console` redirected to `/login` | Pending |

## Material changes

- `vendor_app/vendor_app/doctype/{committee,committee_member,committee_note,user_signature,rfq_opening_settings,request_for_quotation,supplier_quotation}/`: opening DocTypes and controllers now live in Vendor App.
- `vendor_app/vendor_app/custom/`: RFQ closing, committee, and Supplier Quotation sealing fields.
- `vendor_app/hooks.py`: opening scripts, sealing permissions, committee notification, and commercial-open override.
- `vendor_app/public/js/rfq_opening.js`, `todo.js`, `committee_note_list.js`, `request_for_quotation_list.js`: opening and evaluation list actions.
- `vendor_app/api/rfq_opening.py`, `console.py`, `technical_evaluation.py`, `quotation.py`: retargeted opening calls and Vendor App error messages.
- `vendor_app/patches/` and `patches.txt`: opening defaults, two-stage status, and Technical Failed preservation.
- `vendor_app/tests/test_rfq_opening.py`: ownership and sealing checks.

## Deviations and remaining risks

- Desk UI, sealed-quotation browsing, and a live two-stage opening were not verified because the development site has no RFQs and the browser session was not logged in.
- `test-dev.ingentia.erpnow.com.ng` still needs a successful migrate to finish `setup_ingentia_admin_console`.
- Live and production sites were not migrated.
- `rfq_opening_process` remains a separate app for sites that still use it.
- The absorption work is uncommitted on `story/us-vnd-002-07-console-watch-and-requisition-naming`. Later browser review opened C&P Console as `vendor.cp@ingentia.test`. Committee and RFQ list screens were not rechecked in that later session.
- Vendor App remains MIT while the copied opening app is GPL v3; licensing still needs an explicit decision before redistribution.

## Lessons learned

Two-stage opening patches that rewrite Select options must preserve later evaluation statuses, especially when an earlier patch will not run again. Custom JSON `sync_on_migrate` can also rewrite those options, so the stored options and the patches need to agree.

## Next action

Review Committee, RFQ Opening Settings, and the RFQ list on `https://dev-ingentia.erpnow.com.ng`, then include this absorption in the Vendor App pull request to remote `develop`. Related story: [US-VND-004-03](../backlog/stories/US-VND-004-03-absorb-rfq-opening-into-vendor-app.md).

## Correction history

None.
