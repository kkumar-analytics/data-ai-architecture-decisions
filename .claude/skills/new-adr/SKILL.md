---
name: new-adr
description: Draft a new ADR in this repository from an implemented decision, then validate its structure.
disable-model-invocation: true
model: sonnet
argument-hint: "[short decision title]"
allowed-tools: Read Grep Glob Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/validate_adr.py" *)
disallowed-tools: Agent WebFetch WebSearch
---

# New ADR

Requested decision: $ARGUMENTS

If that line has no decision after the colon, ask which decision to record.

Repository rules live elsewhere and apply in full. Follow them; do not restate them:

- `CLAUDE.md` — layout, numbering, cross-file consistency, diagram standard
- `CONTRIBUTING.md` — ADR writing standard
- `docs/sanitization-guidelines.md` — read before writing any content
- `templates/adr-template.md` — the structure of the new file

Open every file with the Read tool, not the shell. Open a supporting file only when its step tells you to; do not load them all up front.

## Steps

1. **Confirm it is real.** The decision must already be implemented. If it is hypothetical, planned or a best-practice opinion, say why it does not belong here and stop.
2. **Check for overlap.** Read the titles and Decision sections in `adr/`. If the request repeats or contradicts an existing ADR, say so and ask how to proceed.
3. **Gather facts.** Read [references/intake.md](references/intake.md) and collect what it lists. Never invent a fact.
4. **Draft** `adr/NNNN-kebab-title.md`, numbered highest existing plus one. Read [references/writing-guide.md](references/writing-guide.md) first.
5. **Validate**, fix every error, and rerun until it passes. Run the command on its own, exactly in this form, with the quoted script path. A relative path, a `cd` prefix or a chained command is not pre-approved:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/validate_adr.py" --strict adr/NNNN-kebab-title.md
   ```

   Fix structure only. If passing would need a fact you do not have (a second alternative, a real con), ask the user instead of writing one.
6. **Index it** using [templates/index-entries.md](templates/index-entries.md), then run the step 5 command again with `--check-index` added after `--strict`.
7. **Review and report.** Run the sanitization checklist on every changed file. Report the files changed, the validator result, open TODOs, and anything you could not verify. Do not commit.

## Examples

Open these only if you are unsure what good output looks like. Both are synthetic; never copy their facts.

- [examples/synthetic-adr.md](examples/synthetic-adr.md) — a complete ADR
- [examples/decision-lines.md](examples/decision-lines.md) — weak and strong Decision sentences and cons
