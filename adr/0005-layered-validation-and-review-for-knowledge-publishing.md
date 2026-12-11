# ADR-0005: Layered Validation and Review for AI Knowledge Publishing

**Status:** Accepted
**Documentation maturity:** Initial
**Date:** 2026
**Project:** AI Observability Platform
**Deciders:** Platform Architecture Lead

## Context

[ADR-0004](0004-git-native-knowledge-over-vector-rag.md) made git-versioned Markdown cards the platform's operator knowledge base. Once a card is merged, every investigating agent can read it and cite it. Most cards are written during or after a live investigation by an agent session, through a capture workflow; a smaller set comes from scheduled producer pipelines that refresh generated reference sections. That leaves a governance problem ADR-0004 does not address: what a card must pass before it reaches the default branch that agents read from.

The source gives two facts that shaped the answer. First, the session that wrote a card is itself an LLM, so it cannot credibly grade its own output. Second, structural checks can confirm that a card is well-formed, but they cannot judge whether a root cause is plausible, whether the card duplicates an existing one, or whether its provenance is adequate.

<!-- TODO(Q1): state the concrete problem that prompted this layered design (e.g. an incident, review load, or a specific risk). Not stated in the source material. -->

## Decision Scope

This ADR covers how knowledge cards are validated, reviewed, made eligible for merge, and recovered after publication. It does not cover the card format, the index-first retrieval protocol, or the split between stable knowledge and live data (all [ADR-0004](0004-git-native-knowledge-over-vector-rag.md)). It does not cover the ticket-qualification gate ([ADR-0001](0001-deterministic-detection-over-llm-qualification.md)), or how producer pipelines obtain their source data.

## Constraints

- **The required CI gate stays offline and deterministic.** This applies to the deterministic validation matrix (schema and index-drift checks, the mechanical linter, the non-LLM test suite), which feeds a single required status check. It does not apply to the LLM review workflow. That is a separate CI workflow; it calls a hosted model and is non-deterministic by nature. "CI is deterministic" is true of the required gate only.
- **One rubric, shared verbatim.** The local reviewer, the CI reviewer, and any human reading the PR apply the same written review rubric, so no reviewer can drift onto a private standard.
- **The authoring session must not control the final semantic verdict.**
- **A human override must stay one action away.**

## Control Layers

The design is defined by which controls are deterministic and which are probabilistic, and by who can change each one.

| Layer | Where it runs | Kind | What it can block | Configuration controlled by |
| :--- | :--- | :--- | :--- | :--- |
| Schema validation: per-domain JSON Schema that rejects unknown fields; id must match filename; ids unique | Local pre-commit and the required CI gate | **Deterministic** | Malformed or ambiguous cards | Repository (schema files) |
| Cross-link resolution: validated link types must resolve to a real card | Local and required CI gate | **Deterministic** | Dangling references. Some link types are plain text and are *not* validated | Repository (compiler) |
| Index-drift check: regenerated index byte-compared against the committed one | Local and required CI gate | **Deterministic** | A card changed without its index being regenerated | Repository (compiler) |
| Mechanical evidence linter, e.g. evidence section with a query block, a quantified figure and a named source | Local and required CI gate | **Deterministic** | Cards missing required provenance structure | Repository (linter) |
| Quality ratchet: legacy violations waived by content hash; editing a waived card voids its waiver | Local and required CI gate | **Deterministic** | Any *new* lint debt | Repository (baseline file) |
| Publishing script preflight: abort if anything outside the knowledge folder is dirty; require a fresh, hash-matching review receipt before a branch is created; branch fresh from the default branch; regenerate the index on that base | Author's machine | **Deterministic** | Unreviewed or out-of-scope changes entering a PR | Repository, but executed by the author |
| Local pre-publish reviewer: a separate OS subprocess with no memory of the authoring session, capped at a bounded number of rounds | Author's machine | **Probabilistic** | Nothing, on its own. A card that does not converge is still published, marked as capped, with a visible note in the PR | Author (which reviewer CLI is used is chosen locally) |
| CI semantic reviewer: GitHub Agentic Workflows with GitHub Copilot, applying the shared rubric | GitHub Actions | **Probabilistic** | Auto-merge, by withholding approval | Repository |
| Rubric-change guard: if the PR edits the rubric, the reviewer reads the rubric from the PR's *base* commit and caps its own verdict at "request changes" | GitHub Actions | **Deterministic constraint on a probabilistic step** | A PR loosening the standard it is judged against | Repository |
| Merge-eligibility guards: auto-merge armed only on approval *and* an opt-in label, a dedicated knowledge branch prefix, every changed file inside the knowledge folder, no later human change request; re-evaluated on every run, with auto-merge actively disarmed if the PR becomes ineligible | GitHub Actions | **Deterministic** | Merge of anything outside the narrow knowledge path | Repository |
| Repository settings: required status check on the default branch; auto-merge allowed; stale approvals dismissed when new commits are pushed | GitHub repository settings | **Deterministic** | Merge before the required gate is green; approve-then-amend | Repository admins, **outside version control** |

**How the layers combine:** each deterministic layer is a necessary condition. CI LLM approval is also necessary for auto-merge, but it is never sufficient. Auto-merge completes only once the required deterministic gate is green.

```mermaid
flowchart LR
    classDef capture fill:#6d28d9,stroke:#ddd6fe,color:#f5f3ff,stroke-width:1.5px,stroke-dasharray: 4 3
    classDef gate fill:#b45309,stroke:#fbbf24,color:#fffbeb,stroke-width:2px
    classDef optimize fill:#0f766e,stroke:#5eead4,color:#f0fdfa,stroke-width:2px,stroke-dasharray: 4 3
    classDef store fill:#334155,stroke:#94a3b8,color:#f1f5f9,stroke-width:1.5px
    classDef change fill:#7c3aed,stroke:#c4b5fd,color:#f5f3ff,stroke-width:2px

    Author["Capture workflow<br/><small>agent-authored card</small>"]:::capture
    LocalLLM["Local LLM reviewer<br/><small>probabilistic · shift-left only</small>"]:::optimize
    Publish["Publishing script<br/><small>scope · receipt · fresh branch</small>"]:::gate
    DetCI["Required CI gate<br/><small>schema · links · index drift · lint · ratchet</small>"]:::gate
    CILLM["CI LLM reviewer<br/><small>probabilistic · adversarial backstop</small>"]:::optimize
    Rubric[("Review rubric<br/><small>read from base commit</small>")]:::store
    Guards{"Merge-eligibility guards<br/><small>label · branch · paths · no human objection</small>"}:::gate
    Human["Human override<br/><small>remove label · request changes</small>"]:::change
    Main[("Default branch<br/><small>what agents read</small>")]:::store

    Author --> LocalLLM --> Publish
    Publish --> DetCI
    Publish --> CILLM
    Rubric --> CILLM
    CILLM -->|"approve"| Guards
    DetCI -->|"green"| Guards
    Human -.-> Guards
    Guards -->|"all hold"| Main
```

## Decision

Knowledge cards reach the default branch only when every deterministic validation and merge-eligibility check passes and a CI LLM reviewer, applying a rubric that the PR under review cannot alter, approves — LLM approval can arm auto-merge but can never override a failed deterministic gate or a human objection.

<!-- TODO(Q2): confirm auto-merge was enabled in production and that cards merged without human approval. If a human always merged, reword: "LLM approval is a precondition for merge, and a human completes it". -->

## Reviewer Independence

"Independent reviewer" can mean three different things. Each is assessed separately below.

- **Execution independence: strong for both reviewers.** The local reviewer runs as a separate OS process with no memory of the authoring session. The CI reviewer runs in GitHub Actions, entirely outside the author's environment.
- **Configuration independence: weak locally, partial in CI.**
  - Locally, the author's environment decides which reviewer runs, and the receipt it produces can be fabricated. The design treats it as a convenience for that reason, not as a control.
  - In CI, the rubric is protected: it is read from the base commit.
  - The source material does not document whether the CI reviewer's own workflow definition, prompt or model configuration is protected from changes made in the PR it is reviewing. A PR that touches any file outside the knowledge folder is ineligible for auto-merge, but that is a merge guard; it is not protection for the reviewer that runs on that PR.
  <!-- TODO(Q3): confirm whether the reviewer workflow runs from the base branch, or whether workflow files are protected (e.g. CODEOWNERS / branch protection). -->
- **Semantic independence: limited by design.**
  - Both LLM reviewers apply the same rubric. That keeps them consistent, but a blind spot in the rubric is a blind spot in both reviewers.
  - The two reviewers may also run models with similar failure tendencies.
  - Only the deterministic layers are independent of model judgment.
- **Prompt injection through card content.**
  - A card body is untrusted text. The CI reviewer reads it during review, and agents read it again at investigation time.
  - The source material documents no defense specific to injection.
  - What does hold: the label, branch, path, required-check and human-objection guards do not consult the model. An injected "approve" therefore cannot merge anything outside the knowledge path, and cannot bypass a red deterministic gate.
  - What it *can* do is help a plausible but wrong card get approved.
  <!-- TODO(Q4): add any injection-specific controls that existed; otherwise this stays a residual risk. -->

## Relationship to ADR-0001: Consequence-Based Trust Boundaries

[ADR-0001](0001-deterministic-detection-over-llm-qualification.md) keeps the LLM out of ticket qualification entirely. This ADR lets an LLM approval arm a merge. These two choices are consistent: in both ADRs, model authority is set by what a wrong output causes and by how it is detected and reversed. "LLM" versus "no LLM" is not the deciding criterion.

| Dimension | Ticket qualification (ADR-0001) | Knowledge publishing (this ADR) |
| :--- | :--- | :--- |
| Trigger | Recurring, unattended sweep across every workspace | An authored pull request |
| Cost of a wrong output | Engineering work created for a team; backlog noise; erosion of trust in the automation | A misleading card available for agents to cite |
| Visibility and reversal | Ticket must be triaged and closed by a human | Every card change is a reviewable diff in git history; reverted by a normal PR |
| Damping before harm | None between qualification and ticket filing | Unreviewed (draft-tier) cards must be cited with their tier; cards point to live tools rather than holding live values ([ADR-0004](0004-git-native-knowledge-over-vector-rag.md)) |
| Model authority | None in the gate | Necessary but never sufficient, inside deterministic guards |

<!-- TODO(Q5): if a formal risk assessment drove this, say so; as written this is the architectural rationale, not a documented assessment. -->

## Alternatives Considered

1. **Local pre-publish review as the only semantic gate.** It is a fast check that runs before a PR exists, so it was kept as a shift-left pre-check. It was rejected as the backstop because the authoring session controls the environment that produces the receipt, so nothing stops a receipt from being fabricated. The adversarial check had to run somewhere the author does not control.
2. **Separate review and auto-merge workflows chained by a workflow-run trigger.** This was the earlier implemented design. It was needed because an event created by the workflow's own built-in token cannot start a new workflow run. It was replaced by one consolidated workflow that both reviews and arms or disarms auto-merge.

<!-- TODO(Q6): add any further alternatives actually weighed (e.g. human-only review, no LLM review, LLM review without auto-merge), each with its real reason for losing; or confirm none. -->

## Trade-offs

**Pros of the chosen route:**
- The required gate is offline and reproducible. Schema, link, index and lint failures give the same result on every run.
- The semantic backstop runs outside the authoring session's control.
- A PR cannot weaken the standard it is judged against; rubric changes always need a human.
- Auto-merge does more than arm once. It is disarmed again if the PR later becomes ineligible, for example after a later push or a human change request.
- Opting out is one human action and keeps the LLM review intact.

**Cons / risks of the chosen route:**
- An LLM approval, combined with a green deterministic gate, can merge a well-formed card that is plausible but wrong.
- The local receipt proves nothing against a careless or compromised authoring session; it only speeds up honest ones.
- A card that does not converge within the bounded local rounds is still published, though it is visibly marked.
- Some cross-link types are not validated, so the deterministic layer does not catch those broken references.
- The ratchet waives existing debt rather than forcing it down; old cards can keep violating the current standard until someone edits them.
- Correctness depends on repository settings that live outside version control and can drift silently.

## Failure Modes and Mitigations

| Failure Mode | Mitigation |
| :--- | :--- |
| Authoring session fabricates a review receipt | CI LLM reviewer runs independently of the receipt |
| PR loosens the rubric it is judged against | Rubric read from the base commit; verdict capped at "request changes" |
| New commits pushed after approval | Stale approvals dismissed; guards re-evaluated and auto-merge disarmed |
| Reviewer verdict arrives after the initial run | Review event triggers a full re-check of every guard |
| Card changed without index regeneration | Byte-compare index-drift check fails the required gate |
| Index generated against an outdated base | Publishing script regenerates the index on a fresh branch from the default branch |
| New lint debt introduced | Ratchet: only content-hash-matched legacy violations are waived |
| PR touches files outside the knowledge folder | Path guard makes it ineligible for auto-merge |

## Post-Publication Recovery

**What the design gives you:**
- Every card change is a commit in git history, and auto-merged PRs are squash-merged as a single commit. That gives version history and rollback through an ordinary revert PR.
- The index is a derived, deterministic artifact. After a revert it is regenerated, and the index-drift check fails if it is not.
- Producer pipelines mark reference entries that disappear upstream as deprecated instead of deleting them silently.

**What the source material does not document** (residual risks and future considerations):
- A defined rollback procedure, including whether a revert PR goes through the same gate as an additive change.
- **Review traceability:** local review receipts are deliberately not committed, so the local verdict is not retained after publishing. Only the PR's CI review record persists.
- **Usage traceability:** there is no documented link between the card version an agent read and the conclusion or ticket it produced. A bad card cannot be traced forward to what it influenced.
- **Revocation:** there is no mechanism for withdrawing a card that agents have already used, beyond reverting it.

<!-- TODO(Q7): confirm whether any rollback/revocation procedure or card-version traceability existed. -->

## Residual Risks

- Shared semantic blind spots: both LLM reviewers use the same rubric.
- Prompt injection that helps a plausible but wrong card get approved.
- It is unconfirmed whether the CI reviewer's own configuration is protected from the PR under review.
- The recovery and traceability gaps listed above.
- Draft-tier cards are readable by agents; the only control is that agents must cite the tier.
- Repository settings drifting outside version control.
- No false-approve or false-reject rate is claimed; the source material contains no such measurement.

<!-- TODO(Q8): state whether producer-pipeline PRs pass through the CI LLM reviewer and auto-merge, or are human-merged. -->
<!-- TODO(Q9): add observed outcomes only if real ones exist. -->

## Operational Consequences

- **The rubric becomes a governed artifact.** Every change to it needs human approval, so someone owns its evolution.
- **Someone owns the deterministic baseline.** That covers schemas, linter rules and the ratchet file; shrinking waived debt is planned work, not something that happens on its own.
- **Repository settings become an operational dependency.** The required check, auto-merge permission and stale-approval dismissal must be audited, because nothing in version control enforces them.
- **Someone triages exceptions.** Capped cards, "request changes" verdicts and rubric-change PRs land with a human reviewer.
- **The human override is part of the process.** Removing the opt-in label routes a PR to manual review without discarding the LLM review.
- **Removing bad knowledge is ordinary engineering work.** A revert PR, followed by index regeneration.

## Revisit Triggers

- A card that later proves wrong is merged through the automated path.
- The rubric starts changing often enough that human approval of rubric changes becomes a bottleneck.
- The CI reviewer's model or hosting changes.
- The gaps in reviewer-configuration protection, rollback, or usage traceability are closed. When that happens, re-document the affected layers.

## Related Decisions

[ADR-0001](0001-deterministic-detection-over-llm-qualification.md) (deterministic gate for ticket creation) · [ADR-0004](0004-git-native-knowledge-over-vector-rag.md) (knowledge storage, format and retrieval).

## Sanitization Note

Repository, workflow, script, label, branch and environment-variable names, card identifiers, card counts and the review-round limit have been generalized per [`docs/sanitization-guidelines.md`](../docs/sanitization-guidelines.md). The control layers, how they combine, and the trust boundaries are reproduced as implemented.
