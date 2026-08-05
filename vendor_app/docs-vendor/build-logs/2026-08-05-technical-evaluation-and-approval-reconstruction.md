# Build Log: Technical evaluation and commercial-gating reconstruction

| Field | Value |
|---|---|
| Date | 2026-08-05 |
| Author | Codex |
| Story | `N/A` |
| Epic | `EPIC-VND-005` |
| Requirements | `CP-S1-09`, `CP-S1-10`, `CP-S1-11`, `CP-S1-16`, `CP-X05`, `CP-X06` |
| Branch | `N/A` |
| Pull request | `Not opened` |
| Status | Reconstructed |

## Intended outcome

Backfill the recent sequence that introduced technical evaluation workflow, average-score logic, final approval gates, and commercial-opening restrictions.

## Starting context

The relevant commit cluster is:

- `6afeac4` Add RFQ technical evaluation approval gate
- `3ce861c` Move technical approval to evaluation workflow
- `cb80683` Improve RFQ portal evaluation workflow

This cluster was also accompanied by requirement updates and follow-on uncommitted work to strengthen final-approval UX and hide premature commercial actions.

## Plan

1. Introduce technical evaluation controls after bid opening.
2. Support evaluator assignment, per-evaluator drafts, and average score summaries.
3. Gate commercial progression behind final technical approval.

## Work performed

This phase introduced the most workflow-sensitive behavior in the current product. Technical evaluation moved from a vague requirement into a concrete `Vendor Technical Evaluation` workflow with evaluator assignment, score capture, final approvers, and commercial-opening guards.

The implementation then evolved to:

- reuse evaluator-specific drafts instead of duplicating them;
- show evaluation summaries at RFQ level;
- calculate average scores per supplier quotation;
- separate evaluator actions from final-approver actions; and
- block commercial bid exposure until technical approval is complete.

Recent uncommitted work in the repo extends that by introducing `Send for Approval`, `Technical Final Approval`, and additional visibility gating in the console and RFQ form.

## Decisions and tradeoffs

| Decision | Alternatives considered | Reason |
|---|---|---|
| Use a workflow-backed evaluation document | Store scores only on RFQ or supplier quotation records | Separate evaluation docs support per-evaluator ownership and approval routing |
| Average evaluator scores before commercial progression | Use only one final score or manual offline averaging | The business requirement explicitly expects averaging against a threshold |
| Keep commercial opening server-guarded as well as UI-guarded | Rely only on button visibility | Procurement-stage protection is too important to trust only client behavior |

## Problems, failed approaches, and recovery

This area required several iterations because the original flow still allowed premature commercial opening and mixed evaluator/final-approver responsibilities too loosely. The recent refactor moved approval authority onto the evaluation workflow itself and then tightened the RFQ action model around it.

## Verification evidence

| Acceptance criterion or requirement | Evidence | Result |
|---|---|---|
| `CP-S1-09` threshold-based progression exists | Current evaluation APIs and summary logic | Pass |
| `CP-S1-10` average-score logic exists | Current summary and average-calculation code | Pass |
| `CP-S1-11` final-approval gate exists | Current workflow, approval logic, and commercial-opening guard | Pass |

## Material changes

- [api/technical_evaluation.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/technical_evaluation.py): evaluation workflow, summaries, notifications, gating
- [api/rfq_opening.py](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/api/rfq_opening.py): server-side commercial opening guard
- [public/js/vendor_technical_evaluation.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/public/js/vendor_technical_evaluation.js): evaluation-form actions
- [public/js/request_for_quotation.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/public/js/request_for_quotation.js): RFQ evaluation actions
- [vendor_app/page/cp_console/cp_console.js](/home/frappe/frappe-bench-dev/apps/vendor_app/vendor_app/vendor_app/page/cp_console/cp_console.js): console summaries and action visibility

## Deviations and remaining risks

The approval UX is still mid-transition. The repo now has both committed evaluation-workflow changes and uncommitted hardening for `Send for Approval` and commercial-action suppression. That should be treated as active work rather than settled historical behavior.

## Lessons learned

Workflow-heavy procurement logic is where "vibing" breaks down fastest. Once scoring, approval, and sealed/commercial visibility depend on each other, we need explicit story boundaries and verification notes or the system becomes very hard to reason about.

## Next action

Convert the in-progress final-approval hardening into one or two explicit `US-VND-005-*` stories and log future changes as live build notes rather than retroactive summaries.

## Correction history

- 2026-08-05: Entry created retrospectively from repository history and current implementation state.

