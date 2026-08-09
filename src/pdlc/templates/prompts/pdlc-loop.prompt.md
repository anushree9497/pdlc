---
mode: agent
description: "Full quality loop — AI review + scans + drift check → fix → repeat until clean."
---

# Quality Loop (Review + Scan + Verify)

Run AI code review, SonarQube/BlackDuck scans, and spec drift check in a loop. Fix everything before PR.

## Instructions

1. Ask (or use defaults):
   - Max iterations: **3**
   - Scans: SonarQube + BlackDuck (both)
   - AI Review: Open Code Review
   - Fix threshold: Critical + High + Major

2. For each iteration (1 to max):

   a. **AI Code Review** — run:
   ```bash
   ocr review
   ```
   Captures: bugs, security issues, performance, architecture concerns.

   b. **SonarQube + BlackDuck scan** — use **pdlc-scans MCP** tool `scan_all`.
   Captures: code smells, vulnerabilities, CVEs, license violations.

   c. **Merge findings** — deduplicate across AI review and scans:
   ```
   Iteration 1/3 — Combined Findings
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   Source         Critical  Major  Minor
   AI Review           1      2      1
   SonarQube           0      1      3
   BlackDuck           1      0      0
   ─────────────────────────────────────
   Total               2      3      4
   ```

   d. **Fix** — apply fixes for Critical + Major findings:
   - Read `.pdlc/patterns.yaml` — fixes MUST follow existing patterns
   - Read `specs/stories/<story_id>/EDR-*.md` — fixes MUST NOT violate the design (get story ID from `.pdlc/pipeline-state.yaml`)
   - Edit the code directly
   - For overlapping findings (same line from both AI review and SonarQube), fix once

   e. **Test** — verify fixes don't break anything:
   ```bash
   dotnet test --no-build --verbosity minimal
   ```
   If tests fail, revert the last fix and skip that finding.

   f. **Verify specs** — check that fixes didn't create drift:
   Search for `@spec:` anchors in code, verify referenced docs in `specs/stories/` exist.
   If drift found, update the `@spec` anchors.

   g. **Check** — if zero Critical/Major findings across all sources, DONE.

   h. **Report** iteration:
   ```
   Iteration 2/3:
   AI Review:  1 critical fixed, 2 major fixed
   SonarQube:  1 major fixed
   BlackDuck:  1 critical fixed (updated NuGet package)
   Remaining:  4 minor (manual review)
   Tests: ✅  Spec drift: ✅
   ```

3. **Final report**:
   ```
   Quality Loop Complete
   ━━━━━━━━━━━━━━━━━━━━━
   Iterations:    2/3
   AI Review:     3 fixed, 1 skipped (minor)
   SonarQube:     1 fixed, 3 skipped (minor)
   BlackDuck:     1 fixed
   Tests:         All passing
   Spec drift:    None
   
   Ready for PR: ✅
   ```

4. If all clean: "Run `/pdlc-pr` to create the pull request."

## Rules
- Max 3 iterations (prevent infinite loops)
- Always run tests after fixing — revert if tests break
- Always verify specs after fixing — update anchors if needed
- AI review Critical findings MUST be fixed
- License violations: ALWAYS flag, never auto-fix
- Fixes MUST follow .pdlc/patterns.yaml
- Deduplicate: if AI review and SonarQube flag the same line, count once
- Stop early if no new fixes possible
