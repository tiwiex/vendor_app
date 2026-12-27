# Vendor App Build Logs

## Purpose

Build logs are the implementation journal for `vendor_app`. They explain what was attempted, what changed, how the result was verified, and what still needs attention.

These logs are meant to support:

- engineering continuity;
- story and branch traceability;
- procurement-workflow audit understanding; and
- onboarding for anyone joining the project after implementation has already started.

## Directory contents

| Path | Purpose |
|---|---|
| [`TEMPLATE.md`](TEMPLATE.md) | Copy for each new build-log entry |
| [`index.md`](index.md) | Reverse-chronological register of entries |
| `YYYY-MM-DD-<story-id-or-subject>.md` | One significant delivery or investigation entry |

## Important note on backfilled entries

The first set of logs in this folder was reconstructed on `2026-08-05` from repository history, requirement updates, and current code state because the project began implementation before a formal PRD, epic set, or story backlog existed.

That means:

- early entries are retrospective summaries, not live day-by-day diaries;
- they intentionally group related commits into one coherent implementation milestone;
- they should be treated as honest reconstruction rather than perfect historical transcript.

Future entries should be created during the work, not after the fact.

## When to create an entry

Create a build log for:

- each materially advanced user story;
- a workflow or data-model change with business impact;
- a migration or patch with operational risk;
- a difficult defect investigation;
- a release-preparation batch of changes; or
- a meaningful abandoned or revised approach worth preserving.

## Writing rules

1. Use `TEMPLATE.md`.
2. Separate facts from interpretation.
3. Summarize command results rather than dumping raw terminal output.
4. Link requirement IDs, epic IDs, story IDs, and relevant files where practical.
5. Add every new entry to `index.md`.
6. If a historical entry needs correction, add a dated correction note rather than silently rewriting the narrative.

