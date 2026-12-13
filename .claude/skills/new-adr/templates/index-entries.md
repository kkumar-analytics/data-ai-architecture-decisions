# Index entries

Three places link a new ADR. Replace the braces.

## `README.md`, Architecture Decision Records table

Append one row. A flagship record writes `**Flagship**`.

```markdown
| [{NNNN}](adr/{filename}) | {Short decision title} | Initial |
```

Also check the sentence above that table still describes the maturity mix.

## Case study, "Related decisions" line

Append to the line at the top of the matching file in `case-studies/`:

```markdown
 · [ADR-{NNNN} ({maturity, lowercase})](../adr/{filename})
```

Add a link in the body as well only where the text discusses the decision.

## The new ADR, "Related Decisions" section

Only for ADRs it really depends on. It goes after Operational Consequences.

```markdown
## Related Decisions

[ADR-{MMMM}]({other-filename}) ({what it covers}).
```

Ask before adding a back-link to the older ADR.
