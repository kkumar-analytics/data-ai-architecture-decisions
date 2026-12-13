<!-- SYNTHETIC EXAMPLE: a fictional system for illustration and tests. Not a real decision. Never publish under adr/. -->
# ADR-0001: Queue-Backed Workers Over Synchronous Thumbnail Generation

**Status:** Accepted
**Documentation maturity:** Initial
**Date:** 2026
**Project:** Sample Media Library
**Deciders:** Application Architecture Lead

## Context

A fictional media library generated thumbnails inside the upload request. Large images made uploads slow, and a failed resize made the whole upload fail even though the original file had been stored.

## Constraints

- An upload must succeed even when resizing fails.
- The two-person team cannot operate a self-hosted message broker.

## Decision

Generate thumbnails in worker processes fed by a managed queue, so that uploads complete without waiting for resizing.

## Alternatives Considered

1. **Synchronous resizing with a longer timeout.** The smallest change, but it keeps upload success tied to resize success.
2. **A nightly batch job.** Cheap and simple, but users would wait up to a day to see a thumbnail.

## Trade-offs

**Pros of the chosen route:**
- Uploads no longer fail because resizing failed.

**Cons / risks of the chosen route:**
- A thumbnail can be briefly missing, so the interface needs a placeholder state.
- Messages that keep failing accumulate and have to be inspected.

## Operational Consequences

Someone owns the dead-letter queue: reviewing failed messages and replaying them after a fix.
