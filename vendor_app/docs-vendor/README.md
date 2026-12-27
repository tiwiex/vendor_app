# Vendor App Documentation

This folder introduces a lightweight product and delivery structure for `vendor_app` so we can stop relying on memory and conversation history for scope control.

The intent is simple:

- define what the product is trying to do;
- group work into durable epics;
- express delivery as user stories on story branches; and
- keep traceability aligned with the existing `Vendor Requirement` register.

## Recommended working set

Web access on a site with Vendor App installed: `/cp_implementation_plan`. On the Ingentia development site: `https://dev.ingentia.erpnow.com.ng/cp_implementation_plan`. Existing site login and access rules apply. Use **Print / Save PDF** on the page to export it.

- [C&P implementation plan](planning/cp-implementation-plan.md): indicative 12-week completion and rollout plan with weekly Gantt, owners, dependencies and acceptance gates; also available as [printable HTML](planning/cp-implementation-plan.html) and [PDF](planning/cp-implementation-plan.pdf)
- [PRD.md](PRD.md): product direction, scope, goals, users, and delivery principles
- [DEVELOPMENT_PROCESS.md](DEVELOPMENT_PROCESS.md): how work should move from requirement to branch to evidence
- [backlog/README.md](backlog/README.md): backlog model, traceability, and branch naming
- [backlog/STORY_TEMPLATE.md](backlog/STORY_TEMPLATE.md): standard story format
- [backlog/epics](backlog/epics): grouped delivery outcomes for the current procurement scope

## Relationship to the requirement register

The requirement register in `Vendor Requirement` remains the operational source for coverage tracking, questions, and implementation status. The documents in `docs-vendor` translate those requirements into a product narrative and a backlog shape that supports branching, review, CI, and release discipline.

In practice:

- the requirement register answers: "What business requirement exists and what is its current implementation status?"
- the PRD answers: "What product are we building and what outcomes matter?"
- epics answer: "How is the work grouped?"
- user stories answer: "What is the next deliverable slice?"

## Suggested next steps

1. Use the PRD as the stable product reference.
2. Refine one epic at a time into story files under a future `backlog/stories/` folder if you want full story-per-file tracking.
3. Name implementation branches `story/<story-id-lowercase>-<short-description>`.
4. Keep requirement IDs in story traceability so the docs and the requirement register stay in sync.

