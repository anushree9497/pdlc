---
name: sp.pdlc-verify
description: Check for spec drift — code that changed without updating specs, or specs with no implementation.
---

# Spec Drift Detector

Run SpecLoom's deterministic drift and lint gates to catch mismatches between specs and code.

## Instructions

1. Run **lint** to check spec quality:
   ```bash
   specloom lint
   ```
   This catches: missing acceptance lines, bad numbering, approved blocks depending on drafts, dangling `needs` edges.

2. Run **verify** to check drift:
   ```bash
   specloom verify
   ```
   This catches:
   - **STALE** — code file changed but `@spec:ID#hash` anchor is outdated
   - **ORPHAN** — `@spec` anchor in code but no matching spec block
   - **UNBOUND** — spec block exists but no code references it

3. Present findings:

   | Finding | Type | File | Spec |
   |---------|------|------|------|
   | Hash mismatch | STALE | Controllers/UserController.cs | BRD-12345 |
   | No spec found | ORPHAN | Services/PaymentService.cs | — |
   | No code anchor | UNBOUND | specs/stories/12345/EDR-12345.md | EDR-12345 |

4. For STALE findings: offer to update the spec or the code.
5. For ORPHAN findings: offer to create a spec block or remove the anchor.
6. For UNBOUND findings: remind that implementation is pending.

## When to Use
- Before creating a PR (`/sp.pdlc-pr`)
- In CI as a gate: `specloom verify --format github` (exit 1 on findings)
- After major refactoring
- During code review

## Rules
- NEVER auto-fix drift silently — always show the user what changed
- STALE findings are the most critical — code and spec disagree
