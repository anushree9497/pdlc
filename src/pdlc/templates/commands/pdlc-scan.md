---
name: sp.pdlc-scan
description: Run SonarQube and/or BlackDuck scans using the pdlc-scans MCP server.
---

# Code Quality & Security Scanner

Run SonarQube and BlackDuck scans on the current project.

## Instructions

1. Use the **pdlc-scans MCP** tool `scan_all` to run both scans at once.
   Or use `sonarqube_scan` and `blackduck_scan` individually.

2. The MCP tools return JSON results and save them to `.pdlc/scans/`.

3. Present results as a summary:

   **SonarQube:**
   | Severity | Count | Example |
   |----------|-------|---------|
   | Critical | 2 | SQL injection in UserController.cs |

   **BlackDuck:**
   | Severity | Component | Issue |
   |----------|-----------|-------|
   | High | log4net 2.0.8 | CVE-2023-XXXX |

4. Suggest: "Run `/sp.pdlc-fix` to auto-fix, or `/sp.pdlc-loop` for scan-fix-rescan cycle."
