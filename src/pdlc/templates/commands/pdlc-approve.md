---
name: sp.pdlc-approve
description: Review and approve BRD/ARD/EDR docs. Sets docs_approved in pipeline state. Appends to master docs.
---

# Approve Design Documents

Mark story-level BRD/ARD/EDR as reviewed and approved. This unlocks the automated pipeline (Phase 2-4).

## Usage

```
/sp.pdlc-approve                    ← approve all docs for current story
/sp.pdlc-approve --doc BRD          ← approve only BRD
/sp.pdlc-approve --doc EDR          ← approve only EDR (after Phase 2.2)
```

## Instructions

1. **Detect story ID** — read from `.pdlc/pipeline-state.yaml` or ask the user.

2. **Find story docs** — look in `specs/stories/<story_id>/`:
   - `BRD-<story_id>.md`
   - `ARD-<story_id>.md`
   - `EDR-<story_id>-<service-name>.md` (may not exist yet in orchestration)

3. **Show document summary** for review:

   ```
   Documents for Story #12345
   ━━━━━━━━━━━━━━━━━━━━━━━━━━

   📄 BRD-12345.md (Business Requirements)
      Acceptance Criteria: A1, A2, A3, A4
      Impacted Services: auth-service, notification-service

   📄 ARD-12345.md (Architecture Decisions)
      Decisions: 3 (event-driven messaging, Redis cache, JWT auth)

   📄 EDR-12345-auth-service.md (Engineering Design)
      ⏳ Not yet generated (created in service repo, Phase 2.2)

   Status: BRD ⬜  ARD ⬜  EDR ⏳
   ```

4. **Ask user to confirm**:
   ```
   Have you reviewed these documents?
   
   A) Approve all available docs → unlock automated pipeline
   B) I need to make edits first → open the files for editing
   C) Approve specific doc only (e.g., just BRD)
   ```

5. **If user picks B** — list the file paths and stop:
   ```
   Edit these files, then run /sp.pdlc-approve again:
     specs/stories/12345/BRD-12345.md
     specs/stories/12345/ARD-12345.md
   ```

6. **On approval** — update `.pdlc/pipeline-state.yaml`:

   For BRD + ARD approval (orchestration/standalone):
   ```yaml
   brd_approved: true
   ard_approved: true
   brd_approved_at: "2026-08-08T09:00:00"
   ard_approved_at: "2026-08-08T09:00:00"
   docs_approved: false          # true only when ALL docs (incl EDR) are approved
   ```

   For EDR approval (service repo, after Phase 2.2):
   ```yaml
   edr_approved: true
   edr_approved_at: "2026-08-08T09:30:00"
   docs_approved: true           # now ALL docs are approved
   ```

7. **Append to master docs** — after approval, append a section to the master:

   For **BRD**: append to `specs/BRD-master.md`:
   ```markdown
   ---
   ## Story #12345 — User Password Reset
   *Approved: 2026-08-08 | Source: specs/stories/12345/BRD-12345.md*

   <content from BRD-12345.md>
   ```

   For **ARD**: append to `specs/ARD-master.md`:
   ```markdown
   ---
   ## ADR: Event-Driven Messaging for Password Reset (Story #12345)
   *Approved: 2026-08-08 | Source: specs/stories/12345/ARD-12345.md*

   <content from ARD-12345.md>
   ```

   For **EDR**: append to `specs/EDR-master.md`:
   ```markdown
   ---
   ## Story #12345 — auth-service Design
   *Approved: 2026-08-08 | Source: specs/stories/12345/EDR-12345-auth-service.md*

   <content from EDR-12345-auth-service.md>
   ```

   If master files don't exist, create them with a header:
   ```markdown
   # Business Requirements Document (Master)
   
   Living document — each approved story's requirements are appended below.
   Individual story docs: `specs/stories/<story_id>/`
   ```

8. **Publish approved docs to wiki** via Azure DevOps MCP `wiki_upsert_page`:
   - path: `PDLC/<STORY_ID>/BRD` (individual)
   - path: `PDLC/Master/BRD` (master, updated)

9. **Git commit**:
   ```bash
   git add specs/ .pdlc/pipeline-state.yaml
   git commit -m "pdlc: docs approved for story #<ID>"
   ```

10. **Print next step**:

    If BRD + ARD approved (orchestration):
    ```
    ✅ BRD + ARD approved for Story #12345
       Master docs updated: specs/BRD-master.md, specs/ARD-master.md
       Wiki synced.

       Next: Run pdlc open-service to set up service repos.
       EDR will be generated and approved per service.
    ```

    If EDR approved (service repo):
    ```
    ✅ All docs approved for Story #12345 (auth-service)
       Master docs updated: specs/EDR-master.md
       Wiki synced.

       Next: Run /sp.pdlc-ship Story #12345 --approved
       The automated pipeline will now execute Phase 2.3 → PR.
    ```

## Rules
- NEVER auto-approve — always require explicit user confirmation
- NEVER modify the content of docs during approval — only set status flags
- ALWAYS append to master docs on approval
- ALWAYS publish to wiki on approval
- ALWAYS commit the approval state to git
