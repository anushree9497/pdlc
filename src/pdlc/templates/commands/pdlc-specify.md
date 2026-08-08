---
name: sp.pdlc-specify
description: Define requirements with BRD/ARD/EDR context compiled in. Replaces /sp.specify for PDLC projects.
---

# PDLC-Aware Specification (Feed-Forward)

Define requirements with full context from BRD, ARD, and EDR documents.

## Prerequisites Check

Before starting, check if design documents exist:

1. **Get story ID** — read from `.pdlc/pipeline-state.yaml`, or ask the user.

2. Look for `specs/stories/<story_id>/BRD-*.md`.

3. If **BRD exists** → proceed to Instructions (full feed-forward mode).

4. If **NO BRD exists** → ask the user:

   ```
   No BRD found in specs/stories/<story_id>/. Two options:
   
   A) Generate them first (recommended)
      → Run /sp.pdlc-wiki to generate BRD/ARD/EDR from the user story.
      → Then come back to /sp.pdlc-specify.
   
   B) Skip documents (brownfield quick-start)
      → I'll define requirements from the user story directly.
      → No document traceability. Tests won't map to BRD criteria.
      → You can generate docs later with /sp.pdlc-wiki.
   ```

5. If user picks **B**, proceed to Instructions but skip all steps that reference BRD/ARD. Use the user story as the sole input. Add a warning at the end: "⚠️ Running without BRD/ARD/EDR. Guardrails are limited to coding patterns only."

## Instructions

1. **Load compiled context** — run:
   ```bash
   specloom compile --task <TASK_ID> --persona engineer --budget 8000
   ```
   If no task ID, compile for the current feature:
   ```bash
   specloom flow status
   ```
   Use the compiled bundle as your primary context.

2. **Read additional context**:
   - `specs/stories/<story_id>/` — BRD, ARD, EDR for this story
   - `.pdlc/patterns.yaml` — coding patterns/guardrails (if exists)
   - `.pdlc/service-registry.yaml` — service dependencies

3. **Check for EDR**: If `specs/stories/<story_id>/EDR-*.md` doesn't exist yet, tell the user:
   ```
   No EDR found. Run /sp.pdlc-wiki to generate EDR from this service's code.
   Or: the pipeline (/sp.pdlc-ship) generates EDR in Phase 2.2.
   Proceeding with BRD + ARD constraints only.
   ```

4. **Extract constraints from the documents**:
   - From **BRD**: acceptance criteria → these become your test cases
   - From **ARD**: architecture decisions → these constrain your design (e.g., "use event-driven, not REST")
   - From **EDR** (if exists): technical design → these define exact endpoints, data models, patterns

5. Now run the standard specification flow. For each requirement:
   - State the requirement
   - Reference the source document: "Per BRD-12345 acceptance criterion A3..."
   - Note any constraints from ARD/EDR

6. Save specification to `.specify/specs/` following spec-kit-plus format.

7. **Advance SpecLoom flow**:
   ```bash
   specloom flow approve
   ```

8. Next: "Run `/sp.pdlc-plan` to create a technical plan."

## Context Files (MANDATORY — read ALL before specifying)
- `specs/stories/<story_id>/` — BRD/ARD/EDR for this story
- `specs/BRD-master.md` — master BRD (for cross-story context)
- `.pdlc/patterns.yaml` — coding guardrails
- `.pdlc/service-registry.yaml` — service info
- `.specify/specs/` — existing specifications

## Rules
- NEVER specify requirements that contradict the BRD
- NEVER propose architecture that contradicts the ARD
- NEVER design differently from the EDR without flagging it
- Always cite the source document for each requirement
