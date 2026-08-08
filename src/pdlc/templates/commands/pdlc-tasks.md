---
name: sp.pdlc-tasks
description: Create sub-tasks in Azure DevOps, then set up each service repo for development.
---

# Azure DevOps Task Creator + Service Setup

Create sub-tasks in Azure DevOps and set up each service repo with PDLC.

## Instructions

1. Ask for the **Azure DevOps Work Item ID** (parent user story) if not provided.

2. Use the **Azure DevOps MCP** tool `wit_work_item` with action `get` to fetch the story details.

3. Read the analysis from the previous `/sp.pdlc-analyze` or ask which services are affected.

4. For each affected service, use the **Azure DevOps MCP** tool `wit_work_item_write` with action `add_child` to create a Task under the parent story:
   - Title: `[<service-name>] <task description>`
   - Description: Include requirements, tech stack, repo URL from `.pdlc/service-registry.yaml`

5. Show results:

   | Task ID | Service | Title | Status |
   |---------|---------|-------|--------|
   | 12346 | auth-service | Implement password reset API | New |
   | 12347 | notification-service | Add password reset email template | New |

6. **Set up each service repo** — run these shell commands:

   For each affected service, execute:
   ```bash
   pdlc open-service <service-name> --story-id <PARENT_STORY_ID> --task-id <TASK_ID> --automate
   ```

   This will clone (if needed), install PDLC commands + MCP + SpecLoom, copy BRD + ARD, and save pipeline state.

7. Show next steps:

   ```
   Service repos are ready. Open each in Visual Studio:
   
   1. auth-service      → ~/pdlc-repos/auth-service
      In Copilot Chat:  /sp.pdlc-ship Story #12345 --automate yes
   
   2. notification-svc  → ~/pdlc-repos/notification-service
      In Copilot Chat:  /sp.pdlc-ship Story #12345 --automate yes
   ```

   For manual mode (without --automate):
   ```
   1. Open service in VS
   2. /sp.pdlc-index      — index existing code
   3. /sp.pdlc-patterns   — extract coding patterns
   4. /sp.pdlc-specify    — define requirements
   5. /sp.pdlc-plan       — create plan
   6. /sp.pdlc-implement  — generate code
   7. /sp.pdlc-test       — generate tests
   8. /sp.pdlc-loop       — quality loop
   9. /sp.pdlc-pr         — create PR
   ```

## Context Files
- `.pdlc/service-registry.yaml`
- `specs/` — BRD/ARD from Phase 1
