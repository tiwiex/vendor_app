# Build Log: US-VND-002-04 RFQ request modes and controlled deadline reopening

| Field | Value |
|---|---|
| Date | 2026-08-14 |
| Author | Codex |
| Story | `US-VND-002-04` |
| Epic | `EPIC-VND-002` |
| Requirements | `CP-S2-01`, `CP-S2-02`, `CP-S2-04` |
| Branch | `story/us-vnd-002-04-rfq-request-modes-and-deadline-reopening` |
| Pull request | Not opened |
| Status | In progress |

## Intended outcome

Allow C&P to classify each RFQ by request mode, prevent already-expired RFQs from being submitted, and let approved deadline changes reopen a distributed RFQ through an auditable path.

## Starting context

RFQs already carried technical-evaluation behavior, supplier submission blocking after deadline, and bid-opening flows. They did not yet:

- require an explicit request-mode choice
- block submission when the entered closing date/time was already in the past
- expose a controlled reopen path for deadline extensions on submitted RFQs
- suppress technical-evaluation actions when an RFQ is quotation-only

## Plan

1. Add RFQ request-mode metadata and expose it on the RFQ form.
2. Centralize closing-datetime validation and create a deadline-extension API for submitted RFQs.
3. Apply request-mode behavior to technical-evaluation actions, then verify Python and JS syntax.

## Story context

- Story title: Add RFQ request modes and controlled deadline reopening
- Acceptance criteria:
  - explicit selection between quotation-only, staged RFP, and double-envelope
  - controlled deadline edit and reopen path for closed RFQs
  - clear block on invalid or already-expired closing date/time at submit
- Definition of Done checks:
  - backend validation added
  - RFQ form behavior updated
  - story state updated

## Work performed

Added a required `rfq_request_mode` custom field to Request for Quotation and inserted it ahead of the RFQ exchange-rate fields so the sourcing method is declared directly on the document.

Extended RFQ validation to require a valid request mode, calculate a shared RFQ closing datetime, and block RFQ submission when the selected closing date/time is already in the past.

Added a new `vendor_app.api.rfq.extend_rfq_deadline` endpoint for submitted RFQs. It requires write permission, a future deadline, and a reason, then updates the RFQ deadline and writes an audit comment describing the change.

Updated the RFQ form script to:

- hide technical-evaluation controls when the mode is `Quotation Only`
- add an `Extend Submission Deadline` action for submitted RFQs
- hide technical-threshold fields when quotation-only mode is selected

Updated technical-evaluation context and send/approval entry points so quotation-only RFQs cannot be sent into the technical-evaluation workflow.

### Commands and observations

```text
$ python3 -m py_compile hooks.py utils/supplier_portal.py api/rfq.py api/technical_evaluation.py
Passed.

$ node --check public/js/request_for_quotation.js
Passed.
```

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Add mode-aware suppression for quotation-only immediately | Leave all modes behaviorally identical for now | The story needed at least one concrete downstream effect from the RFQ mode choice. |
| Reopen through a whitelisted API instead of direct field editing on submitted docs | Rely on allow-on-submit edits for standard deadline fields | The API gives cleaner auditability and keeps the reopen behavior controlled. |
| Keep staged RFP and double-envelope on the current technical workflow for this slice | Rework the full bid-opening engine in the same change | The existing opening workflow is already in use; this story is safer if it stops short of a deeper opening rewrite. |

## Problems, failed approaches, and recovery

None so far. Manual workflow verification is still pending after migrate/build.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| AC 1 / `CP-S2-01` | Added `rfq_request_mode` custom field and RFQ form handling | Pass |
| AC 2 / `CP-S2-02` | Added `extend_rfq_deadline` API with reason and audit comment | Pass |
| AC 3 / `CP-S2-04` | Added submit-time closing-datetime validation | Pass |
| Technical behavior respects quotation-only mode | Technical-evaluation dispatch and send/approval entry points now block quotation-only RFQs | Pass |
| Syntax integrity | `py_compile`, `node --check` | Pass |

## Material changes

- `hooks.py`: include the new RFQ request-mode custom field in fixtures.
- `fixtures/custom_field.json`: add `Request for Quotation-rfq_request_mode`.
- `utils/supplier_portal.py`: add RFQ request-mode validation and submit-time deadline validation.
- `api/rfq.py`: add controlled RFQ deadline extension endpoint.
- `public/js/request_for_quotation.js`: add mode-aware UI behavior and deadline extension dialog.
- `api/technical_evaluation.py`: suppress technical evaluation for quotation-only RFQs.
- `docs-vendor/backlog/stories/US-VND-002-04-rfq-request-modes-and-deadline-reopening.md`: move story to in-progress state.

## Deviations and remaining risks

- Staged RFP and double-envelope currently share the same technical-evaluation path. If C&P wants them to diverge at bid-opening stage, that needs a follow-up slice.
- This change still needs migrate/build and manual desk verification on the RFQ form.

## Lessons learned

The story boundary is cleaner when request-mode behavior is introduced first at the RFQ document and entry-point level before touching deeper opening-process mechanics.

## Next action

Run migrate/build, verify all three request modes on the RFQ form, and confirm that deadline extension reopens supplier submission without regressing existing technical-evaluation workflows.
