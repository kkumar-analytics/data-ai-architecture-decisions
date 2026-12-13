# Intake

Take what the user already gave, including any source document they point to. Ask only for what is missing, in one batch.

| Needed for | Ask |
| :--- | :--- |
| Project | Which case study does this belong to? |
| Context | What was true before the choice, and what forced it? |
| Constraints | Which conditions, if untrue, could have changed the outcome? |
| Decision | What was chosen, and is it running today? Any part designed but not built? |
| Alternatives | What else was actually weighed, what was each good for, and why did it lose? |
| Trade-offs | What has this choice cost or made harder? |
| Operational Consequences | What is now someone's job that was not before? |
| Date and Deciders | Which year or date, and which role decided? |

## When a fact is unknown

- Do not fill the gap with a plausible answer.
- Leave the claim out, and mark the spot with `<!-- TODO(Qn): the specific question -->`, numbered from Q1 within the file.
- If Decision, Alternatives or the cons cannot be supported at all, do not write the file. Say what is missing.

## Implemented versus intended

Describe only what was built. Put undocumented controls or untested behavior in the text as gaps or residual risks, not as features.
