# EPIC-VND-002: Requisition and RFQ foundation

## Outcome

C&P can move from approved requisition to valid RFQ with the correct source traceability, documentation, currency handling, and controlled creation flow.

## Scope and success

This epic covers the upstream internal procurement flow before supplier engagement begins. It succeeds when an RFQ can be created from approved requisitions without losing source intent, budget traceability, or basic RFQ data quality.

## Stories

| Story | Title | State | Requirements |
|---|---|---|---|
| [US-VND-002-01](../stories/US-VND-002-01-budget-approval-prerequisites.md) | Enforce budget approval prerequisites on requisitions | Proposed | `CP-S1-02`, `CP-S1-03` |
| [US-VND-002-02](../stories/US-VND-002-02-source-item-selection-refresh-and-draft-flow.md) | Preserve RFQ source item selection through refresh and draft flow | Done | `CP-S1-04` |
| [US-VND-002-03](../stories/US-VND-002-03-rfq-currency-and-exchange-rate-controls.md) | Finalize RFQ currency and exchange-rate controls | Done | `CP-S1-06` |
| [US-VND-002-04](../stories/US-VND-002-04-rfq-request-modes-and-deadline-reopening.md) | Add RFQ request modes and controlled deadline reopening | Proposed | `CP-S2-01`, `CP-S2-02`, `CP-S2-04` |
| [US-VND-002-05](../stories/US-VND-002-05-preferred-suppliers-and-source-selection-stability.md) | Capture preferred suppliers and preserve source selections | Proposed | `CP-S1-04`, `CP-S2-03` |
| [US-VND-002-06](../stories/US-VND-002-06-console-navigation-and-source-item-stability.md) | Harden console navigation and source-item workspace stability | In progress | `CP-S1-04`, `CP-S2-03` |
| [US-VND-002-07](../stories/US-VND-002-07-console-live-record-watcher.md) | Watch C&P Console for new records | In progress | `CP-X02` |
| [US-VND-002-08](../stories/US-VND-002-08-requisition-label-and-req-naming.md) | Show Material Request as Requisition with REQ- naming | In progress | `CP-S1-01` |
| [US-VND-002-09](../stories/US-VND-002-09-cp-roles-and-department-requisitions.md) | Manage C&P roles and department requisitions | In progress | `CP-S1-01`, `CP-X02` |
| [US-VND-002-10](../stories/US-VND-002-10-returned-requisition-amend.md) | Amend returned requisitions without a cancel step | In progress | `CP-S1-01` |
| [US-VND-002-11](../stories/US-VND-002-11-console-action-log.md) | Show C&P action steps in the admin console | In progress | `CP-S1-01`, `CP-X02` |
