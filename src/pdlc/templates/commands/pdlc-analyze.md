---
name: sp.pdlc-analyze
description: Identify which microservices are affected by a user story and start a SpecLoom feature flow.
---

# Multi-Service Story Analyzer

Analyze a user story to identify which microservices need changes and start a structured feature flow.

## Instructions

1. Read the **service registry** from `.pdlc/service-registry.yaml`.
   If missing, tell the user: "Run `pdlc discover --auto` first to register your services."

2. If the user gave an Azure DevOps work item ID, use the **Azure DevOps MCP** tool `wit_work_item` with action `get` to fetch the story details.

3. For each service in the registry, determine:
   - Is this service affected? (YES/NO)
   - Impact: **PRIMARY** (core logic), **SECONDARY** (supporting), **MINOR** (config/routing only)
   - What changes are needed (new endpoints, modified logic, new entities, config)
   - Which files/folders would be created or modified (use .NET conventions: Controllers/, Services/, Repositories/, Models/)

4. Present results:

   | Service | Impact | Changes Needed |
   |---------|--------|---------------|
   | auth-service | PRIMARY | New password reset endpoints, token service |
   | notification-service | SECONDARY | New email template for password reset |

5. **Start a SpecLoom feature flow** for this story:
   ```bash
   specloom flow start "Story #<ID>: <title>"
   ```
   This creates the feature structure in `specs/` with a unique feature ID.

6. Ask: "Create sub-tasks in Azure DevOps for each affected service?"

7. If yes, use the **Azure DevOps MCP** tool `wit_work_item_write` with action `add_child` to create sub-tasks under the parent story for each affected service.

8. Recommend next: "Run `/sp.pdlc-wiki` to generate BRD/ARD/EDR, then open **auth-service** and run `/sp.specify`."

## Context Files
- `.pdlc/service-registry.yaml`

## Rules
- Only identify services in the registry
- Be specific about file paths using .NET conventions
- PRIMARY = business logic changes, SECONDARY = supporting, MINOR = config only
