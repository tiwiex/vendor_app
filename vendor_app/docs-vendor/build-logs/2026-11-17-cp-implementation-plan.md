# Build Log: C&P implementation plan and Gantt

| Field | Value |
|---|---|
| Date | 2026-11-17 |
| Author | Codex |
| Story | N/A (planning documentation; no product implementation) |
| Epic | EPIC-VND-001 through EPIC-VND-006 |
| Requirements | Existing C&P scope and backlog; no live requirement changes |
| Branch | Existing `fix/vendor-requirement-migration-order`; documentation only |
| Pull request | Not opened |
| Status | Verified artifacts; stakeholder review pending |

## Intended outcome and starting context

The user requested an implementation plan with a Gantt similar to the Flux Logistics proposal. Vendor App already contained a PRD, requirements source, C&P workbook, epics, stories, implementation code and historical build evidence. The Flux reference was located in the m2m_website repository under `www/proposal/fluxlogistics/implementation-only-proposal.html` and read locally.

## Work performed

Created a [12-week completion and rollout plan](../planning/cp-implementation-plan.md), [printable HTML](../planning/cp-implementation-plan.html), and [PDF](../planning/cp-implementation-plan.pdf). Followed the reference's workstream, weekly Gantt and milestone acceptance structure while tailoring scope to the existing C&P module. Included ownership, dependencies, indicative staffing, UAT, migration, pilot, recovery, handover and existing requirement/story references. Added the plan to the documentation landing page.

## Decisions and tradeoffs

The schedule is an indicative baseline from kickoff, subject to current-state validation and staffing confirmation at M1. It is not a copy of Flux's 20-week finance scope. Existing source and historical labels are distinguished from deployed readiness. No pricing, calendar commitment, requirement status update or completed feature claim was introduced.

## Verification evidence

| Check | Result |
|---|---|
| Gantt structure | Ten activity rows, each with twelve weekly cells; ranges agree with workstream windows |
| Local Markdown links | Resolved against the planning directory |
| Explicit story IDs | Matched existing backlog story files |
| HTML/PDF generation | Generated with markdown2 and WeasyPrint from the Markdown source |
| PDF integrity | Eight pages, with extractable text on every page |
| Gantt visual review | Rendered PDF page 3 to PNG and inspected; complete chart fits landscape page |
| Whitespace | `git diff --check` passed |

## Deviations and remaining risks

Business review, actual kickoff/calendar dates, live requirement reconciliation, team availability and production readiness remain pending. Application tests, deployment and browser checks were not run because this change only adds planning documents. Existing unrelated `vendor_app/patches.txt` modification was preserved. No product story states were changed.

## Next action

Review the plan with C&P leadership and confirm kickoff, staffing and the Week 1 assessment. Refine implementation through the existing stories after scope acceptance.

## Web access follow-up

Added `vendor_app/www/cp_implementation_plan.html` using the reviewed HTML, with repository-relative documentation links converted to plain labels so the website does not expose broken document routes. The page uses the existing site authentication/access hooks and includes Print / Save PDF. Documented the route `/cp_implementation_plan` in the documentation landing page. This serves the existing document within Frappe; no separate hosting service is involved.

Verification: HTTP request to the configured local Frappe upstream with the development site's Host header returned 302 for the signed-out request. Authenticated page rendering and external DNS/TLS access were not verified. `git diff --check` passed after the web-page addition.

## PDF colour follow-up

The user reported browser PDF output losing table and Gantt backgrounds. Added standard and WebKit `print-color-adjust: exact` rules in both HTML copies, explicit print header/bar colours, and visible Gantt cell borders. Regenerated the standalone PDF with WeasyPrint and visually inspected its Gantt page: navy headers and teal activity cells are present. Browser print output remains to be confirmed by the user; a browser or printer setting may override the requested colours. No application workflow or access changes were made.

## Sender attribution follow-up

At the user's request, added **Sent by GCET** beneath the document metadata in the Markdown source, printable HTML and web page. Regenerated the PDF and confirmed the sender label appears on its first page and once in each HTML copy. This is document attribution only; no message was sent externally.

## Ingentia proposal branding follow-up

Reviewed the existing Ingentia proposal library and HRMS implementation-plan header under `/home/frappe/frappe-bench/apps/m2m_website/m2m_website/www/proposal/ingentia/`. Reused its GCET and Ingentia Energies logos, navy-to-teal cover treatment, gold accent and white logo panels. Updated the web and printable HTML headers, retained Sent by GCET, added source logo assets beside the Markdown plan, and regenerated the PDF. Logos are embedded in HTML to avoid external image dependencies.

Verification: inspected the rendered PDF cover and corrected an initial sender/logo overlap; final cover shows both logos, sender, title and schedule metadata clearly. Parsed both HTML copies to confirm two valid embedded logo images, ten Gantt rows and retained print colour rules. Confirmed two logo images and sender text on the PDF first page. `git diff --check` passed. Authenticated browser rendering remains unverified. The reference proposal files were read only.

## Reference cleanup follow-up

At the user's request, removed the guide proposal attribution and source-path paragraph from the customer-facing plan. Reworded the executive summary to describe this plan directly. Updated Markdown and both HTML copies, regenerated the PDF, and verified the removed guide's name is absent from all four deliverables. Retained historical investigation context in this internal log.
