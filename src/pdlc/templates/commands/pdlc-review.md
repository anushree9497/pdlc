---
name: sp.pdlc-review
description: Run AI code review (Open Code Review) and feed findings back for fixing.
---

# AI Code Review (Review-Fix Loop)

Run Open Code Review to get line-level findings, then fix them before PR.

## Instructions

1. **Run AI code review** on the current diff:
   ```bash
   ocr review
   ```
   This reviews the git diff against the base branch using deterministic rules + LLM analysis.

   For brownfield full-file review (first time setup):
   ```bash
   ocr scan --path src/
   ```

2. **Parse findings** — OCR returns structured JSON with:
   - Severity: Critical / Major / Minor / Info
   - Category: Bug, Security, Performance, Style, Architecture
   - File + line number
   - Description + suggested fix

3. **Present findings to user**:

   ```
   AI Code Review Results
   ━━━━━━━━━━━━━━━━━━━━━━
   
   🔴 Critical (1):
   │ UserController.cs:45 — SQL injection via string concatenation
   │ Fix: Use parameterized query with SqlParameter
   
   🟠 Major (2):
   │ AuthService.cs:112 — Async method missing CancellationToken
   │ PaymentService.cs:78 — Null reference: GetUser() can return null
   
   🟡 Minor (1):
   │ OrderRepository.cs:23 — Magic number 30 should be a named constant
   
   Total: 4 findings (1 critical, 2 major, 1 minor)
   ```

4. **Ask user**: "Fix all findings? Or review individually?"
   - **Fix all**: Apply all fixes, following `.pdlc/patterns.yaml`
   - **Review individually**: Show each finding, ask accept/skip

5. **Apply fixes** — for each accepted finding:
   - Edit the code directly
   - Follow existing patterns from `.pdlc/patterns.yaml`
   - Read `specs/stories/<story_id>/EDR-*.md` to ensure fixes don't violate design (get story ID from `.pdlc/pipeline-state.yaml`)
   - Do NOT change business logic — only fix the flagged issue

6. **Re-review** after fixing:
   ```bash
   ocr review
   ```
   If new findings from fixes → fix those too (max 3 iterations).

7. **Report**:
   ```
   AI Review Complete
   ━━━━━━━━━━━━━━━━━━
   Findings: 4 → 0
   Fixed: 3 (1 critical, 2 major)
   Skipped: 1 (minor — magic number, manual review)
   Iterations: 2
   ```

8. Next: "Run `/sp.pdlc-loop` for SonarQube/BlackDuck scans, or `/sp.pdlc-pr` if ready."

## Context Files
- `.pdlc/patterns.yaml` — coding patterns (fixes must follow these)
- `specs/stories/<story_id>/EDR-*.md` — design (fixes must not violate)

## Rules
- Critical findings MUST be fixed before PR
- NEVER change business logic while fixing review findings
- NEVER suppress warnings without user approval
- License/legal findings: flag only, never auto-fix
- Max 3 review-fix iterations to prevent loops
