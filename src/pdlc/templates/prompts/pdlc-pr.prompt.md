---
mode: agent
description: "Run all gates (specs, scans, tests, docs), then create a PR. Blocks if gates fail."
---

# Azure DevOps PR Creator (Gated)

Run all quality gates, then create a pull request. BLOCKS if any gate fails.

## Instructions

1. **Run ALL gates before creating PR**:

   a. **Tests gate**:
   ```bash
   dotnet test --verbosity minimal
   ```
   If tests fail → STOP. "❌ Tests failing. Fix before creating PR."

   b. **Spec drift gate**:
   Search for `@spec:` anchors in code, verify referenced docs in `specs/stories/` exist.
   If STALE/ORPHAN findings → STOP. "❌ Spec drift detected. Run `/pdlc-verify` to fix."

   c. **Spec quality gate**:
   Check spec files for completeness (has acceptance criteria, has status, etc.).
   If findings → WARN (non-blocking): "⚠️ Spec quality issues found. Consider fixing."

   d. **AI code review gate**:
   ```bash
   ocr review
   ```
   If Critical findings → STOP. "❌ AI review found critical issues. Run `/pdlc-review` or `/pdlc-loop`."
   If only Minor/Info → WARN (non-blocking).

   e. **Scan gate** (if pdlc-scans MCP available):
   Use `scan_all` tool. If Critical or High findings → STOP. "❌ Critical scan findings. Run `/pdlc-fix`."

   f. **Test coverage gate**: Check that BRD acceptance criteria have matching tests:
   - Read `specs/stories/<story_id>/BRD-*.md` — list all acceptance criteria (A1, A2, ...) (get story ID from `.pdlc/pipeline-state.yaml`)
   - Search test files for `@spec:BRD-*` anchors
   - If any acceptance criterion has NO test → STOP. "❌ BRD criteria A3 has no test. Run `/pdlc-test`."
   - If NO BRD exists (brownfield/quick-start) → SKIP this gate with note:
     "⚠️ No BRD found — coverage gate skipped. Consider generating BRD with `/pdlc-wiki`."

   g. **Docs gate**: Check if docs exist:
   - `docs/API-REFERENCE.md` updated? (if new endpoints were added)
   - `docs/DATA-MODELS.md` updated? (if new entities were added)
   If missing → WARN: "⚠️ Docs not updated. Run `/pdlc-docs`."

2. **Show gate results**:
   ```
   PR Readiness Gates
   ━━━━━━━━━━━━━━━━━━
   ✅ Tests:       All passing (23/23)
   ✅ Spec Drift:   No drift detected
   ⚠️ Spec Lint:   1 warning (missing acceptance line)
   ✅ AI Review:    No critical findings
   ✅ Scans:        No critical/high findings
   ✅ BRD Coverage: 3/3 acceptance criteria have tests
   ⚠️ Docs:        API-REFERENCE.md not updated
   
   Result: READY (2 warnings)
   ```

3. If all blocking gates pass, **export docs**:
   Copy docs from `specs/stories/<story_id>/` to `docs/`.

4. Get the current branch: `git branch --show-current`

5. Read context from:
   - `specs/` — specifications
   - `specs/stories/<story_id>/` — design documents
   - `.pdlc/scans/` — scan results

6. Generate PR description:
   - **Summary** — what this change does
   - **User Story** — linked work item
   - **Specs** — which spec documents were implemented (with IDs)
   - **Changes** — files grouped by type (Controllers, Services, Tests)
   - **Documents** — BRD/ARD/EDR created or updated
   - **Gate Results** — pass/fail for each gate
   - **Testing** — test results summary

7. Use **Azure DevOps MCP** to create PR and link work item.

8. Show: "PR created. View at: <url>"

## Context Files
- `specs/`
- `specs/stories/<story_id>/` — approved BRD/ARD/EDR for this story
- `.pdlc/scans/`
- `docs/`

## Rules
- NEVER create PR if tests fail
- NEVER create PR if AI review has Critical findings
- NEVER create PR if BRD acceptance criteria are untested
- NEVER create PR if spec drift detected (STALE or ORPHAN)
- NEVER create PR if Critical/High scan findings exist
- Warnings are shown but don't block
