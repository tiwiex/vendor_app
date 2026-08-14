# Vendor App Product Backlog

## Purpose

This backlog translates the [PRD](../PRD.md) and the existing `Vendor Requirement` register into implementation groupings that fit branch-based delivery.

It is intentionally lightweight. The goal is to create enough structure to support planning, story branches, CI review, and release discipline without freezing the team in process.

## Traceability model

```text
Vendor Requirement -> PRD theme -> Epic -> User story -> Branch -> Pull request -> Verification evidence -> Merge
```

Every story should:

- identify the user and outcome;
- reference one or more requirement IDs such as `CP-S1-11` or `CP-X05`;
- include observable acceptance criteria;
- identify dependencies or assumptions;
- use a stable story ID in the branch and PR; and
- record how the change was verified.

## Epic roadmap

| ID | Epic | Outcome | Suggested sequence |
|---|---|---|---|
| [EPIC-VND-001](epics/EPIC-VND-001-delivery-governance.md) | Delivery governance and traceability | Work moves through repeatable branches, stories, and evidence | 1 |
| [EPIC-VND-002](epics/EPIC-VND-002-requisition-and-rfq-foundation.md) | Requisition and RFQ foundation | C&P can move from requisition to valid RFQ with traceability and correct currency/document handling | 2 |
| [EPIC-VND-003](epics/EPIC-VND-003-supplier-portal-and-notifications.md) | Supplier portal and notifications | Suppliers receive, save, and submit quotations through a reliable portal and notification layer | 3 |
| [EPIC-VND-004](epics/EPIC-VND-004-bid-opening-and-committee-controls.md) | Bid opening and committee controls | Technical and commercial opening follow enforced committee-driven sequencing | 4 |
| [EPIC-VND-005](epics/EPIC-VND-005-technical-evaluation-and-approval.md) | Technical evaluation and approval | Evaluators score bids, approvers gate progression, and commercial opening follows approved averages | 5 |
| [EPIC-VND-006](epics/EPIC-VND-006-commercial-award-and-post-award.md) | Commercial, award, and post-award operations | Commercial evaluation, award evidence, and receipt-side continuity are represented in-system | 6 |

The sequence reflects dependency, not fixed sprint timing. Some epics can run in parallel once their shared data and workflow assumptions are stable.

## Story states

| State | Meaning |
|---|---|
| Proposed | Captured but not refined |
| Ready | Refined enough for a story branch |
| In progress | Being implemented now |
| In review | Code and evidence are under review |
| Done | Delivered and verified |
| Blocked | Waiting on a decision, dependency, or environment |

## Branch and pull-request convention

Use:

```text
story/us-vnd-003-01-rfq-supplier-invitation-template
```

PR titles should begin with the same story ID:

```text
US-VND-003-01: Add RFQ supplier invitation template resolution
```

## Story filing recommendation

The backlog now uses `backlog/stories/` as the canonical home for user-story state. EPIC files should stay concise and link outward to story files rather than embedding full story content inline. When new work is identified, create or update the story file first, then branch from that story so console tracking, build logs, and requirement traceability all point at the same identifier.
