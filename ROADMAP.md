# Project Roadmap

This roadmap is the shared progress ledger for the Topic Video Engine. Statuses reflect evidence currently recorded in the repository, not optimism.

## Current snapshot

- **Project shape:** local-first vertical-video renderer with sample creative profiles.
- **First pilot:** Paranormal Case File, about Skinwalker Ranch.
- **Current production maturity:** early prototype. Rendering and pre-flight review exist; the end-to-end approved, evidence-backed, motion-rich production workflow is not yet proven.
- **Tests:** 64 passing on 2026-12-20 (`.venv/bin/python -m unittest discover -s tests`).
- **Draft pipeline:** `python -m src.pipeline.produce_draft` renders the Skinwalker Ranch pilot end to end in about 40 s locally: 5 shots, 49.5 s, AAC narration verified, asset audit PASS, 6 of 7 claims verified, 1 flagged unverified. Output stays a watermarked preview until the creative brief records human approval.
- **Publishing:** manual. Do not automate publishing before the first Reel is published and reviewed.

## Milestones

| ID | Milestone | Status | Exit criteria |
|---|---|---|---|
| M0 | Define creative and quality gates | Done (2026-12-20) | Creative brief required for final output; evidence statuses required; tests pass; audit checks are trustworthy |
| M1 | Produce and publish first Reel | Awaiting human review | Skinwalker Ranch pilot reviewed, rendered, checked on a phone, and manually published |
| M2 | Make production repeatable | Planned | Documented idea-to-export workflow; timeline/audio/captions and real motion represented and validated |
| M3 | Add assisted automation | Later | Automation prepares work but pauses for human approval before creative production |
| M4 | Learn from performance | Later | Record post-level metrics and use them to inform future experiments without treating correlation as proof |

## Immediate next actions

1. Human review of the pilot draft: watch it on a phone and work through the `human_review_checklist` in the quality report.
2. Resolve or cut the one unverified claim, then record approval in `prototypes/paranormal_case_file/creative_brief.json`.
3. Render the approved final, publish manually, and link the Reel here (closes M1).
4. Benchmark: a full draft currently renders in ~40 s on an M-series laptop, so no paid infrastructure is needed yet.

Done for M0: test suite recorded; brief and evidence status required for final export; audit reports audio, assets, evidence, pacing and safe areas; timeline model for scene timing, narration, captions and audio; header contrast guard for bright plates such as document scans.

## Working rules

- Human approval is required before a creative brief enters production.
- Every factual claim needs a traceable source and an explicit verification status.
- A broad source does not automatically substantiate a precise statistic or benchmark.
- Prefer small, reviewable changes over broad rewrites.
- Keep infrastructure local and low-cost until measured needs justify a change.
- Update this file when a milestone changes, and link evidence such as test output, a rendered preview, or a published Reel.
