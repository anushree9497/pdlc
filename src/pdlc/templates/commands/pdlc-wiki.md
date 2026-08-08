---
name: sp.pdlc-wiki
description: Generate BRD, ARD (and EDR if in service repo) as SpecLoom spec blocks. Save per-story. Publish to wiki.
---

# Design Document Generator (SpecLoom + Wiki)

Generate structured design documents. Saved per-story in `specs/stories/<story_id>/`.

## Auto-Detection

| Running in | Generates | Why |
|-----------|-----------|-----|
| Orchestration repo | BRD + ARD only | EDR needs to see actual service code |
| Service repo | EDR (+ BRD/ARD if missing) | Can see code structure and patterns |
| Standalone repo | BRD + ARD + EDR | All in one place |

## Instructions

1. **Get story ID** — from user input, or read from `.pdlc/pipeline-state.yaml`.

2. **Create story folder**: `specs/stories/<story_id>/`

3. **Detect context**: Check if `.pdlc/service-registry.yaml` has multiple services.
   - If YES → orchestration repo → generate BRD + ARD only
   - If NO → check for existing code (`.cs` files)
     - If code exists → service/standalone → generate EDR (and BRD/ARD if not in `specs/stories/<story_id>/`)
     - If no code → standalone greenfield → generate BRD + ARD + EDR

4. Ask which documents to generate (or auto-select based on context):
   - **BRD** (Business Requirements Document) — from user story + acceptance criteria
   - **ARD** (Architecture Decision Record) — from technical analysis
   - **EDR** (Engineering Design Record) — from code analysis + design decisions

5. **Create SpecLoom spec blocks**. Use `specloom flow start` if a feature flow doesn't exist:
   ```bash
   specloom flow start "Story #<ID>: <title>"
   ```

   **BRD sections**: Executive Summary, Business Requirements, Acceptance Criteria (A1, A2...), Impacted Services, Dependencies, Success Metrics.

   **ARD sections**: Decision Title, Status (Proposed/Accepted), Context, Decision, Alternatives Considered, Consequences.

   **EDR sections** (only in service/standalone repo):
   - Read existing code first: `*.csproj`, `Program.cs`, Controllers/, Services/
   - Read `.pdlc/patterns.yaml` if exists
   - Generate: Overview, Technical Requirements, Architecture (matching existing patterns), Data Model Changes, API Changes, Security Considerations, Testing Strategy.
   - Reference actual file paths and patterns from this repo.

6. **Save to story folder**:
   - `specs/stories/<story_id>/BRD-<story_id>.md`
   - `specs/stories/<story_id>/ARD-<story_id>.md`
   - `specs/stories/<story_id>/EDR-<story_id>-<service-name>.md`

7. **Export docs**:
   ```bash
   specloom export
   ```

8. **Publish to Azure DevOps Wiki** via MCP tool `wiki_upsert_page`:
   - path: `PDLC/<STORY_ID>/<DOC_TYPE>`
   - content: exported markdown

9. Confirm:
   ```
   📄 Docs generated for Story #12345:
      specs/stories/12345/BRD-12345.md
      specs/stories/12345/ARD-12345.md
   
   ⚠️ These are DRAFTS — review before approving.
   Next: Review the docs, then run /sp.pdlc-approve
   ```

## Where Documents Live

| Location | Purpose |
|----------|---------|
| `specs/stories/<id>/` (Git) | Per-story docs — source of truth for that story |
| `specs/BRD-master.md` (Git) | Living master doc — approved stories appended here |
| `specs/ARD-master.md` (Git) | Living master doc — all architecture decisions |
| `specs/EDR-master.md` (Git) | Living master doc — all engineering designs |
| Azure DevOps Wiki | Published for PMs/BAs to read (synced via MCP) |

## Context Files
- `.specify/specs/` — spec-kit-plus specification documents
- `.pdlc/patterns.yaml` — coding patterns (for EDR generation in service repo)
- `.pdlc/service-registry.yaml` — determines orchestration vs service mode

## Rules
- ALWAYS save per-story, NEVER overwrite another story's docs
- ALWAYS mark generated docs as DRAFTS until approved via /sp.pdlc-approve
- NEVER append to master docs here — that happens only on approval
