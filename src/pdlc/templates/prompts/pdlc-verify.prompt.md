---
mode: agent
description: "Check for spec drift — code that changed without updating specs, or specs with no implementation."
---

# Spec Drift Detector

Run deterministic drift and lint gates to catch mismatches between spec documents and code.

## Instructions

1. **Check spec quality** — verify spec files for completeness:
   - Has acceptance criteria
   - Has status field
   - No bad numbering
   - No approved blocks depending on drafts
   - No dangling `needs` edges

2. **Check drift** — search for `@spec:` anchors in code, verify referenced docs in `specs/stories/` exist:
   - **STALE** — code file changed but `@spec:ID#hash` anchor is outdated
   - **ORPHAN** — `@spec` anchor in code but no matching spec document
   - **UNBOUND** — spec document exists but no code references it

3. Present findings:

   | Finding | Type | File | Spec |
   |---------|------|------|------|
   | Hash mismatch | STALE | Controllers/UserController.cs | BRD-12345 |
   | No spec found | ORPHAN | Services/PaymentService.cs | — |
   | No code anchor | UNBOUND | specs/stories/12345/EDR-12345.md | EDR-12345 |

4. For STALE findings: offer to update the spec or the code.
5. For ORPHAN findings: offer to create a spec document or remove the anchor.
6. For UNBOUND findings: remind that implementation is pending.

## When to Use
- Before creating a PR (`/pdlc-pr`)
- In CI as a gate
- After major refactoring
- During code review

## Rules
- NEVER auto-fix drift silently — always show the user what changed
- STALE findings are the most critical — code and spec disagree
