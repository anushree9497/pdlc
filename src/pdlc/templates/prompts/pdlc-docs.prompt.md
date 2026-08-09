---
mode: agent
description: "Generate code documentation for a .NET microservice using traceability and code analysis."
---

# Code Documentation Generator

Generate documentation for .NET microservices so new developers can understand the codebase.

## Instructions

1. Check for existing spec documents in `specs/`. If they exist, use them as the foundation:
   - Copy docs from `specs/stories/<story_id>/` to `docs/`
   - The exported `docs/` will include traceability from specs to code via `@spec:ID#hash` anchors.

2. Analyze the current repo:
   - Read `*.csproj` for project structure and dependencies
   - Read `Program.cs` / `Startup.cs` for DI and middleware
   - Read Controllers for API endpoints
   - Read Models/DTOs for data structures
   - Read Services/Repositories for business logic

3. Generate these files:

   **docs/SERVICE-OVERVIEW.md** — Purpose, tech stack, how it fits in the architecture, key decisions.

   **docs/API-REFERENCE.md** — All endpoints: HTTP method, route, request/response bodies, auth, errors, examples.

   **docs/DATA-MODELS.md** — Entities, DTOs, database schema (from EF Core), relationships.

   **docs/GETTING-STARTED.md** — Clone, build, run, env vars, database setup, run tests.

   **docs/ARCHITECTURE.md** — Folder structure, design patterns, service dependencies.

4. Save to `docs/` folder.

5. Optionally publish to Azure DevOps Wiki using the **Azure DevOps MCP** tool `wiki_upsert_page`:
   - path: `Services/<service-name>/<DOC_NAME>`
   - content: the generated markdown

## Rules
- Write for a developer who has NEVER seen this codebase
- Use real code examples from the repo
- Include "gotchas" — non-obvious things
- Keep it concise
- If spec documents exist, link to relevant spec IDs in the docs
