# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A documentation-only portfolio of sanitized architecture decisions (ADRs) and case studies from Google Cloud data/AI platform work. Content is Markdown plus Mermaid diagram sources; there is no build or lint step. Quality is judged on honesty of trade-offs and on nothing identifying leaking.

The only code is the `/new-adr` skill's ADR validator:

- Validate: `python3 .claude/skills/new-adr/scripts/validate_adr.py adr/*.md` (add `--strict` for a new ADR)
- Test: `python3 -m unittest discover -s tests/skills/new-adr`

## Layout and how the pieces connect

- `case-studies/` — one file per project; the hub. It embeds diagrams and indexes the ADRs.
- `adr/` — ADRs, numbered sequentially **across the whole repo** (not per project). New number = highest existing + 1. Filename: `NNNN-kebab-title.md`.
- `diagrams/*.mmd` — Mermaid sources. The same source must be embedded **verbatim** in the case study's fenced ```` ```mermaid ```` block. When you edit one, edit the other so they don't drift.
- `templates/adr-template.md` — the ADR structure (Context, Constraints, Decision, Alternatives Considered, Trade-offs, Operational Consequences). Existing ADRs also carry a `Documentation maturity` line (Flagship / Initial).
- `README.md` — has the Case Studies and ADR tables, plus the repo-structure listing. Update them whenever you add or rename an entry.

## ADR Review Policy

These rules bind the main agent.

- Invoke the `adr-reviewer` subagent only when the user explicitly asks. One request means one run.
- Pass it the ADR path and any focus the user gave, not your own opinion of the ADR.
- Present its findings faithfully, then stop. Do not fix, retry, re-invoke or resume it.
- If its output is partial or unusable, say so and stop.
- A second review, or any remediation, needs a new explicit request from the user.
- The verdict is advice. It does not approve or block anything.

## Rules to follow when editing

- **Sanitization is mandatory.** Read `docs/sanitization-guidelines.md` before adding or changing content. Never name the employer, clients, internal services, URLs, index/table names, ticket keys, project IDs, or exact production thresholds. Use role-based names (e.g. `Scheduled_Detection_Job`). Public technology and vendor names (Cloud Run, Firestore, MCP, etc.) stay specific. Run the checklist in that doc before finishing.
- **Only real, implemented decisions.** No hypothetical or "best practice" write-ups (see `CONTRIBUTING.md`).
- **ADR writing standard:** the Decision section is a single positional sentence. Alternatives need real reasons for losing. Trade-offs must include real cons. Operational Consequences must name what becomes someone's job.
- **Diagram standard:** styled `flowchart` Mermaid, not `C4Context`/`C4Container` syntax. Use `classDef` with a small palette (5–6 classes) applied consistently across a case study's diagram set. Closed-loop case studies get their own narrative loop diagram.
- Recent commits show the repo keeps ADR dates and lifecycle/maturity language aligned with what is actually implemented, so check cross-file consistency (README tables, case-study decision index, ADR headers) after any edit.
