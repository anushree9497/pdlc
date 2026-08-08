---
name: sp.pdlc-implement
description: Generate code enforcing EDR design and coding patterns. Validates against guardrails before writing.
---

# PDLC-Aware Code Generator (Feed-Forward + Guardrails)

Generate code that strictly follows the EDR design, coding patterns, and the approved plan.

## Prerequisites Check

Before starting, verify:

1. Look for `.specify/plans/` (from `/sp.pdlc-plan`).
2. If **no plan exists** → stop:
   ```
   ❌ No plan found in .specify/plans/.
   Run /sp.pdlc-plan first to create a technical plan.
   ```
3. Look for `.pdlc/patterns.yaml`.
4. If **no patterns exist** → warn:
   ```
   ⚠️ No coding patterns found. Run /sp.pdlc-patterns first for brownfield repos.
   Continuing without pattern guardrails — generated code may not match existing style.
   ```
   If user continues, generate code using .NET best practices as default patterns.

## Instructions

1. **Get story ID** — read from `.pdlc/pipeline-state.yaml`, or ask the user.

2. **Load compiled context**:
   ```bash
   specloom compile --task <TASK_ID> --persona engineer --budget 8000
   ```

3. **Read ALL guardrails** (MANDATORY — do NOT skip):
   - `specs/stories/<story_id>/EDR-*.md` — the exact technical design to implement
   - `.pdlc/patterns.yaml` — coding patterns from existing codebase
   - `.specify/plans/` — the approved plan from `/sp.pdlc-plan`
   - `.specify/specs/` — the requirements

4. **Before writing any code, state your guardrails**:
   ```
   Guardrails loaded:
   ✓ DI: Constructor injection, registered in Program.cs
   ✓ API: [ApiController], route /api/v1, returns ActionResult<T>
   ✓ Data: Repository + EF Core, IUnitOfWork
   ✓ Errors: Global ExceptionMiddleware + Result<T>
   ✓ Tests: xUnit + Moq, Should_X_When_Y naming
   ✓ EDR: <key design points from EDR>
   ```

5. **Generate code following the plan** — for each file:
   - Follow the exact structure from `.pdlc/patterns.yaml`
   - Match existing naming conventions, namespace patterns
   - Add `@spec:<SPEC_ID>#<hash>` anchors in code comments for SpecLoom traceability
   - Write tests alongside implementation

6. **Add spec anchors** — in each generated file, add a traceability comment:
   ```csharp
   // @spec:EDR-12345
   ```
   This allows `specloom verify` to detect drift later.

7. **Post-implementation validation**:

   a. Run tests:
   ```bash
   dotnet test --verbosity minimal
   ```

   b. Run spec verification:
   ```bash
   specloom verify
   ```

   c. If violations found, fix before proceeding.

8. **Generate code documentation** alongside implementation:
   - XML doc comments on all public classes and methods
   - Update `docs/API-REFERENCE.md` if new endpoints added
   - Update `docs/DATA-MODELS.md` if new entities added

9. Show summary:
   ```
   Implementation Complete
   ━━━━━━━━━━━━━━━━━━━━━━
   Files created: 5
   Files modified: 2
   Tests: 8 (all passing)
   Spec anchors: 5 (@spec:EDR-12345)
   Guardrail violations: 0
   Docs updated: API-REFERENCE.md, DATA-MODELS.md
   ```

10. Next: "Run `/sp.pdlc-test` to generate remaining test cases, then `/sp.pdlc-loop` for scan-fix cycle."

## Context Files (MANDATORY — read ALL)
- `specs/stories/<story_id>/` — BRD/ARD/EDR for this story
- `.pdlc/patterns.yaml` — coding guardrails
- `.specify/specs/` — requirements
- `.specify/plans/` — approved plan

## Rules
- NEVER generate code without reading patterns first
- NEVER skip adding @spec anchors
- NEVER ignore EDR design — if you disagree, flag it, don't override
- Always generate tests — no untested code
- Always update docs for new public APIs
- Follow existing code style exactly (spacing, naming, structure)
