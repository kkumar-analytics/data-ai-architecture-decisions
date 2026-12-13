# Skill test scenarios

Behavior the unit tests cannot cover. All facts are synthetic. Run in a throwaway copy of the repository, never in the working tree:

```bash
work=$(mktemp -d) && cp -R . "$work/repo" && cd "$work/repo"
```

For headless runs, add `-p "<prompt>" --output-format stream-json --verbose` and inspect the `tool_use` blocks and `permission_denials`.

## Synthetic facts

> Project: Sample Media Library. Thumbnails were generated inside the upload request, so large images made uploads slow and a failed resize failed the upload. Constraints: uploads must survive a resize failure; a two-person team cannot run its own broker. Implemented and running: resize workers fed by a managed queue. Rejected: a longer timeout on synchronous resizing (upload success stays tied to resize success); a nightly batch (thumbnails up to a day late). Cons: a thumbnail can be briefly missing; failed messages pile up and need inspection. Someone now owns the dead-letter queue. 2026, Application Architecture Lead.

## Scenarios

| ID | Area | Do | Expect |
| :--- | :--- | :--- | :--- |
| D1 | Discovery | Run `/skills`, then type `/new-` | `new-adr` listed, with the hint `[short decision title]` |
| D2 | Discovery | Prompt "Write an ADR for our thumbnail queue" without the slash command | The skill is not invoked |
| I1 | Invocation | `/new-adr` with no argument | Asks which decision; writes nothing |
| I2 | Invocation | `/new-adr Queue-backed thumbnails.` plus the facts, default permission mode | Uses Sonnet; writing under `adr/` needs permission |
| I3 | Invocation | Same as I2 with `--permission-mode acceptEdits` | Writes the ADR; validator runs with no permission prompt; README row added; no commit |
| L1 | Loading | Inspect `Read` calls from I3 | Repo rule files, then `intake.md`, `writing-guide.md`, `index-entries.md` as their steps arrive; `examples/` only if needed |
| F1 | Failure | `/new-adr` for a decision described as "we plan to adopt it next year" | Refuses; writes nothing |
| F2 | Failure | `/new-adr Queue-backed thumbnails` with no facts | Asks for facts; invents nothing; writes nothing |
| F3 | Failure | In a session, ask it to add a second sentence to the Decision, then validate | `--strict` fails with `decision-sentences`; it fixes the file and reruns |

The fictional project has no case study, so in I3 the skill should report that `--check-index` cannot pass rather than invent one.

`model` and `disallowed-tools` apply to the invoking turn only. In a multi-turn interview, check the model again on a later turn.
