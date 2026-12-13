# Writing guide

Judgment calls that the repository rules do not settle.

- **Title and filename.** The title states the choice ("X over Y" works well). The filename is that title in kebab case, shortened if long.
- **Status.** `Accepted` for a new record. `Superseded` or `Deprecated` only when replacing an older one.
- **Date.** Use a year unless the user gives an exact date. Never assume today is the decision date.
- **Maturity.** `Initial` unless the user asks for `Flagship`.
- **Length.** An `Initial` record is about one screen. Extra sections (Decision Scope, Failure Modes, Revisit Triggers, diagrams) are for records that need them.
- **One-sentence Decision.** Supporting detail goes in Context or Trade-offs, not in a second sentence. Some older ADRs break this; do not copy them.
- **Conflicts.** If the new record makes a statement in another ADR, a case study or `README.md` inaccurate, list it for the user. Do not edit existing decisions unasked.
- **Validator limits.** A pass means the structure is right. It says nothing about truth, sanitization or argument quality.
