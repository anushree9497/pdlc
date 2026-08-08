---
name: sp.pdlc-fix
description: Auto-fix SonarQube and BlackDuck findings. No Python needed — YOU fix the code directly.
---

# Scan Finding Auto-Fixer

Fix code quality and security issues found by scans. You do this directly — no helper scripts needed.

## Instructions

1. Read scan results:
   - `.pdlc/scans/sonarqube-results.json`
   - `.pdlc/scans/blackduck-results.json`

2. Prioritize: Critical > High > Major > Medium > Minor.

3. For each finding, apply the fix directly:

   **SonarQube fixes (you edit the code):**
   - **Code smell** → Refactor (rename, extract methods, remove duplication)
   - **Bug** → Fix the logic error
   - **Vulnerability** → Apply secure coding (parameterized queries, input validation)
   - **Security hotspot** → Review and mitigate

   **BlackDuck fixes (you edit .csproj):**
   - **Vulnerable dependency** → Update NuGet package version in .csproj
   - **License violation** → Flag for manual review (DO NOT auto-fix)

4. Rules:
   - NEVER change business logic while fixing
   - NEVER remove security controls
   - Preserve existing .NET patterns (async/await, DI, etc.)
   - License violations: flag only, never auto-fix
   - Add inline comment ONLY for security fixes explaining the mitigation

5. After fixing, show summary:

   | Finding | File | Fix Applied |
   |---------|------|-------------|
   | SQL Injection | UserRepo.cs | Parameterized query |
   | Unused variable | AuthService.cs | Removed |
   | CVE-2023-XXXX | Api.csproj | Updated log4net to 2.0.16 |

6. Suggest: "Run `/sp.pdlc-scan` to verify, or `/sp.pdlc-loop` for automated cycle."

## Context Files
- `.pdlc/scans/sonarqube-results.json`
- `.pdlc/scans/blackduck-results.json`
