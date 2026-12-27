# US-VND-002-06: Harden console navigation and source-item workspace stability

## Header

- Story ID: `US-VND-002-06`
- Title: Harden console navigation and source-item workspace stability
- Epic: `EPIC-VND-002`
- State: In progress

## Story statement

**As a** C&P officer, **I want** the console navigation and source-item workspace to stay usable during long RFQ preparation sessions **so that** I can reach the right menus and complete sourcing without fighting refresh behavior.

## Traceability

- Requirements: `CP-S1-04`, `CP-S2-03`
- Priority: Should
- Dependencies: `US-VND-002-05`
- Planned branch: `story/us-vnd-002-06-console-navigation-and-source-item-stability`
- Planned build note: `2026-08-14-us-vnd-002-06-console-navigation-and-source-item-stability.md`

## Notes and scope

- In scope:
  - searchable console navigation for menu discovery
  - collapsible navigation groups for long admin and setup menus
  - keeping Requirements and Development Tools reachable within the console nav
  - preserving Source Items checkbox selections during background refresh
- Out of scope:
  - RFQ business-rule changes outside source-item stability
  - broader permission redesign for console views
  - mobile redesign of the entire console shell
- Assumptions:
  - the current pain comes from both sidebar density and over-aggressive Source Items refresh behavior
  - users need the admin/documentation views during active procurement work, not only during setup

## Acceptance criteria

1. Given a long menu list, when the user types part of a menu label in the nav search, then matching console views remain visible and non-matching items are hidden.
2. Given grouped console navigation, when the user toggles a group, then that group collapses or expands without affecting the active view.
3. Given the user needs Requirements or Development Tools, when the console is open, then those views remain reachable from the sidebar without layout trapping them off-screen.
4. Given a user has selected Source Items for RFQ generation, when the background refresh runs, then the selected checkboxes remain selected unless the underlying row is no longer eligible.

## Verification plan

- Local checks:
  - verify sidebar search reduces visible menu items
  - verify nav group collapse and expand
- Automated tests:
  - none planned for the front-end shell at this stage
- Manual review or demo:
  - select several Source Items, wait for background refresh, and confirm the selection survives
  - open Development Tools and Requirements from the nav after expanding/collapsing other groups
  - confirm the sidebar scrolls when content exceeds viewport height
- Documentation updates:
  - epic story list
  - story file
- Data or migration impact:
  - none

## Completion evidence

- Pull request:
- Verification summary:
- Follow-up work:
