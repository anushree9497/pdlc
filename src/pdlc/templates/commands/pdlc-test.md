---
name: sp.pdlc-test
description: Generate test cases from BRD acceptance criteria + EDR edge cases. Follows existing test patterns.
---

# Test Case Generator (BRD-Driven + EDR Edge Cases)

Generate structured test cases traced back to BRD acceptance criteria and EDR technical design.

## Prerequisites Check

Before starting, check what test sources are available:

1. **Get story ID** — read from `.pdlc/pipeline-state.yaml`, or ask the user.

2. Look for `specs/stories/<story_id>/BRD-*.md` and `specs/stories/<story_id>/EDR-*.md`.
3. **If BRD exists** → full mode: generate tests from acceptance criteria + EDR edge cases.
4. **If NO BRD exists** → ask:
   ```
   No BRD found in specs/stories/<story_id>/. Two options:
   
   A) Generate BRD first (recommended)
      → Run /sp.pdlc-wiki to generate BRD with acceptance criteria.
      → Then come back to /sp.pdlc-test.
   
   B) Generate tests from code analysis only
      → I'll read the implementation and generate tests for:
        - Every public API endpoint (happy path + error cases)
        - Every service method (unit tests)
        - Edge cases I can infer from the code
      → No BRD traceability. PR coverage gate will be skipped.
   ```
5. If user picks **B**, skip BRD-related steps. Generate tests from code analysis. No `@spec:BRD-*` anchors.

## Instructions

1. **Read test sources** (MANDATORY if available):
   - `specs/stories/<story_id>/BRD-*.md` — acceptance criteria → each becomes at least one test
   - `specs/stories/<story_id>/EDR-*.md` — edge cases, error handling, security → additional tests
   - `.pdlc/patterns.yaml` — existing test patterns (framework, naming, structure)

2. **Read existing tests** to match conventions:
   - Find any `*Tests.cs` or `*Test.cs` file
   - Identify: framework (xUnit/NUnit/MSTest), mocking library (Moq/NSubstitute), naming pattern, folder structure
   - If `.pdlc/patterns.yaml` has a `tests` section, follow it exactly

3. **Generate a test plan** first — show it before writing code:

   ```
   Test Plan for Story #12345
   ━━━━━━━━━━━━━━━━━━━━━━━━━━
   
   From BRD Acceptance Criteria:
   ┌──────┬──────────────────────────────────┬──────────────┐
   │ A#   │ Criterion                         │ Test Type    │
   ├──────┼──────────────────────────────────┼──────────────┤
   │ A1   │ User can request password reset   │ Integration  │
   │ A2   │ Email sent within 30 seconds      │ Integration  │
   │ A3   │ Link expires after 24 hours       │ Unit         │
   └──────┴──────────────────────────────────┴──────────────┘
   
   From EDR Edge Cases:
   ┌──────────────────────────────────┬──────────────┐
   │ Case                             │ Test Type    │
   ├──────────────────────────────────┼──────────────┤
   │ Invalid email returns 404        │ Unit         │
   │ Expired token returns 410        │ Unit         │
   │ Concurrent reset requests        │ Integration  │
   │ SQL injection in email field     │ Unit         │
   └──────────────────────────────────┴──────────────┘
   
   Total: 7 tests (3 integration, 4 unit)
   ```

4. Ask: **"Generate these tests?"**

5. **Generate test files** following existing patterns:

   **Unit tests** — for each service/repository method:
   ```
   Tests/<ServiceName>Tests/
   ├── <Feature>ServiceTests.cs
   ├── <Feature>ControllerTests.cs
   └── <Feature>ValidatorTests.cs
   ```

   **Integration tests** — for each API endpoint:
   ```
   Tests/<ServiceName>.IntegrationTests/
   └── <Feature>ApiTests.cs
   ```

   Each test method:
   - Named per convention (e.g., `Should_ReturnOk_When_ValidEmailProvided`)
   - Has a comment linking to the source: `// Validates BRD-12345 A1`
   - Follows Arrange-Act-Assert pattern
   - Uses the mocking library from patterns

6. **Add spec anchors** for traceability:
   ```csharp
   // @spec:BRD-12345#A1
   [Fact]
   public async Task Should_SendResetEmail_When_ValidEmailProvided()
   {
       // Arrange ...
       // Act ...
       // Assert ...
   }
   ```

7. **Run the tests**:
   ```bash
   dotnet test --verbosity normal
   ```

8. **Report results**:
   ```
   Test Generation Complete
   ━━━━━━━━━━━━━━━━━━━━━━━━
   Tests generated: 7
   Tests passing:   7/7
   BRD criteria covered: 3/3 (100%)
   EDR edge cases covered: 4/4 (100%)
   
   Spec anchors: 7 (@spec:BRD-12345)
   ```

9. Next: "Run `/sp.pdlc-loop` for scan-fix cycle, then `/sp.pdlc-pr` to create PR."

## Context Files (MANDATORY)
- `specs/stories/<story_id>/BRD-*.md` — acceptance criteria
- `specs/stories/<story_id>/EDR-*.md` — edge cases and technical design
- `.pdlc/patterns.yaml` — test patterns and conventions
- `.specify/specs/` — requirements

## Rules
- Every BRD acceptance criterion MUST have at least one test
- Every EDR edge case SHOULD have a test
- Follow existing test framework and naming — do NOT introduce a different one
- Use the mocking library already in the project
- Tests must be independent — no shared mutable state
- Include negative tests (invalid input, unauthorized, not found)
- Add @spec anchors so specloom verify can track coverage
- NEVER generate tests that always pass (no empty assertions)
