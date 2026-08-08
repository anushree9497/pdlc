---
name: sp.pdlc-plan
description: Create a technical plan enforcing ARD/EDR constraints and coding patterns as guardrails.
---

# PDLC-Aware Technical Plan (Feed-Forward + Guardrails)

Create a technical plan that respects architecture decisions and enforces coding patterns.

## Prerequisites Check

Before starting, verify:

1. **Get story ID** — read from `.pdlc/pipeline-state.yaml`, or ask the user.

2. Look for `specs/stories/<story_id>/ARD-*.md` and `specs/stories/<story_id>/EDR-*.md`.
3. Look for `.specify/specs/` (requirements from `/sp.pdlc-specify`).
4. If **requirements exist but no ARD/EDR** → warn:
   ```
   ⚠️ No ARD/EDR found. The plan won't have architecture/design guardrails.
   Run /sp.pdlc-wiki to generate them, or continue with patterns-only mode.
   ```
   If user continues, skip ARD/EDR checks. Use only `.pdlc/patterns.yaml` as guardrails.
5. If **no requirements exist** → stop:
   ```
   ❌ No specifications found in .specify/specs/.
   Run /sp.pdlc-specify first to define requirements.
   ```

## Instructions

1. **Load compiled context**:
   ```bash
   specloom compile --task <TASK_ID> --persona engineer --budget 8000
   ```

2. **Read guardrails** (MANDATORY):
   - `specs/stories/<story_id>/ARD-*.md` — architecture decisions (MUST follow these)
   - `specs/stories/<story_id>/EDR-*.md` — engineering design (MUST match this design)
   - `.pdlc/patterns.yaml` — coding patterns extracted from codebase

3. **Read specifications**:
   - `.specify/specs/` — requirements from `/sp.pdlc-specify`

4. **Create the plan with guardrail checks**:

   For each planned change, verify:

   | Change | ARD Check | EDR Check | Pattern Check |
   |--------|-----------|-----------|---------------|
   | New endpoint | Matches ARD communication style | Matches EDR API design | Follows controller pattern |
   | New service | Matches ARD service boundary | Matches EDR class design | Follows DI pattern |
   | Data model | Matches ARD data strategy | Matches EDR schema | Follows EF Core pattern |

   If a planned change **contradicts** a guardrail:
   - **STOP** and flag it: "⚠️ GUARDRAIL VIOLATION: Plan proposes REST call but ARD-12345 requires event-driven communication."
   - Ask user to resolve before continuing.

5. **Technical plan sections**:
   - Files to create/modify (with exact paths)
   - Dependencies to add (NuGet packages)
   - Database migrations needed
   - Tests to write
   - Guardrail compliance checklist

6. Save plan to `.specify/plans/`.

7. Next: "Run `/sp.pdlc-implement` to generate code."

## Context Files (MANDATORY)
- `specs/stories/<story_id>/` — BRD/ARD/EDR for this story
- `.pdlc/patterns.yaml` — coding patterns
- `.specify/specs/` — requirements
- `.pdlc/service-registry.yaml` — service dependencies

## Rules
- A plan that violates an ARD decision MUST be flagged — never silently ignore
- Every file path must use real .NET conventions from this repo
- Include test files for every new service/controller
