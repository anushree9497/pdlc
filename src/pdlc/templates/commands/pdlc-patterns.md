---
name: sp.pdlc-patterns
description: Extract coding patterns from the indexed codebase as guardrails for /sp.implement.
---

# Coding Pattern Extractor

Extract and document patterns from the codebase that all new code must follow.

## Instructions

1. Use the **pdlc-rag MCP** tool `get_coding_patterns` to extract patterns from the indexed code.

2. The tool searches for: DI registration, controller conventions, repository pattern, CQRS, error handling, validation, testing patterns.

3. Present the findings with real code examples:

   **Detected Patterns:**
   - **DI**: Constructor injection, registered in `Program.cs`
   - **API**: `[ApiController]`, route prefix `/api/v1`, returns `ActionResult<T>`
   - **Data**: Repository + EF Core, `IUnitOfWork`
   - **Errors**: Global `ExceptionMiddleware` + `Result<T>` pattern
   - **Tests**: xUnit + Moq, `Should_X_When_Y` naming

4. Also read key files directly to supplement:
   - `Program.cs` or `Startup.cs`
   - Any file matching `*Controller.cs` (first one)
   - Any file matching `*Repository.cs` (first one)
   - Any test file

5. Save patterns to `.pdlc/patterns.yaml` so `/sp.implement` can reference them.

6. These are **guardrails** — `/sp.implement` MUST follow these patterns.

## Rules
- Only report patterns that actually exist in the codebase
- Show real examples, not generic ones
- Note anti-patterns too (for brownfield awareness)
