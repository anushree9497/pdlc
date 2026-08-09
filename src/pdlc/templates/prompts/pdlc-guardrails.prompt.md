---
mode: agent
description: "Define or update project-level coding guardrails and rules"
---

# Coding Guardrails Setup

Define project-level rules that all generated code must follow.

## Instructions

1. Check if `.pdlc/guardrails.yaml` exists.
   - If YES: show current guardrails and ask what to update
   - If NO: analyze the codebase and suggest guardrails

2. For brownfield projects, read:
   - `Program.cs` or `Startup.cs` — DI pattern, middleware
   - Any `*Controller.cs` — API conventions
   - Any `*Repository.cs` — data access pattern  
   - Any `*Test*.cs` — test framework and naming

3. Generate guardrails covering:
   - **Architecture**: DI pattern, service boundaries, communication style
   - **API**: Controller conventions, routing, response format
   - **Data**: ORM, repository pattern, migrations
   - **Error Handling**: Exception strategy, response codes
   - **Testing**: Framework, naming, coverage expectations
   - **Security**: Auth pattern, input validation, secrets handling
   - **Naming**: Namespace conventions, file naming, variable naming

4. Save to `.pdlc/guardrails.yaml`:
   ```yaml
   architecture:
     di_pattern: "constructor injection, registered in Program.cs"
     communication: "REST for sync, Azure Service Bus for async"
   api:
     controller_base: "[ApiController]"
     route_prefix: "/api/v1"
     response_type: "ActionResult<T>"
   data:
     orm: "Entity Framework Core"
     pattern: "Repository + Unit of Work"
   errors:
     strategy: "Global ExceptionMiddleware + Result<T>"
   testing:
     framework: "xUnit"
     mocking: "Moq"
     naming: "Should_X_When_Y"
   security:
     auth: "JWT Bearer"
     validation: "FluentValidation"
   naming:
     namespaces: "Company.Service.Layer"
     files: "PascalCase"
   custom_rules:
     - "Never use string concatenation for SQL"
     - "All endpoints must have authorization"
     - "No business logic in controllers"
   ```

5. Also save to `.pdlc/patterns.yaml` for backward compatibility (same content, different key names matching existing pattern format).

6. Print:
   ```
   Guardrails saved to .pdlc/guardrails.yaml
   These will be enforced by /pdlc-plan and /pdlc-implement
   ```

## Rules
- Only suggest guardrails that match EXISTING patterns in the codebase
- For greenfield, use .NET best practices as defaults
- User can override any guardrail
- Custom rules are free-form text — anything the team wants to enforce
