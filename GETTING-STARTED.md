# PDLC — Getting Started

AI-powered Product Development Lifecycle for .NET microservices.

**SpecLoom + 3 MCP servers + spec-kit-plus slash commands. Everything runs inside Copilot Chat.**

## How It Works

```
┌──────────────────────────────────────────────────────────┐
│  Visual Studio + GitHub Copilot (Agent Mode)              │
│                                                           │
│  SpecLoom:                                                │
│  ┌──────────────────────────────────────────────────┐    │
│  │ specs/          → BRD, ARD, EDR as spec blocks    │    │
│  │ specloom verify → drift detection (code ≠ spec)   │    │
│  │ specloom export → formatted docs with traceability│    │
│  │ specloom lint   → spec quality gate for CI        │    │
│  └──────────────────────────────────────────────────┘    │
│                                                           │
│  MCP Servers:                                             │
│  ┌──────────────────────────────────────────────────┐    │
│  │ azure-devops  (already connected by you)          │    │
│  │  → create tasks, publish wiki, create PRs         │    │
│  │                                                    │    │
│  │ pdlc-scans   (new — SonarQube + BlackDuck)        │    │
│  │  → scan code, return findings as JSON             │    │
│  │                                                    │    │
│  │ pdlc-rag     (new — LlamaIndex + ChromaDB)        │    │
│  │  → index code, search for relevant context        │    │
│  └──────────────────────────────────────────────────┘    │
│                                                           │
│  Slash Commands (/sp.pdlc-*):                             │
│  ┌──────────────────────────────────────────────────┐    │
│  │ Tell Copilot what to do, which tools to call,     │    │
│  │ and how to present results. Just markdown files.  │    │
│  └──────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

### Where Documents Live

| Document | Git (source of truth) | Azure DevOps Wiki (published) |
|----------|----------------------|-------------------------------|
| BRD/ARD/EDR/HLD/LLD | `specs/` as SpecLoom spec blocks | Published via `/sp.pdlc-wiki` |
| Exported docs | `docs/` via `specloom export` | Published via MCP |
| Code docs | `docs/` via `/sp.pdlc-docs` | Optionally published |

Developers edit specs via PRs. SpecLoom detects drift if code changes without spec updates.
PMs/BAs read the published wiki — no Git needed.

### What Uses What

| Command | Tool Used | Purpose |
|---------|-----------|---------|
| `/sp.pdlc-analyze` | Azure DevOps MCP + SpecLoom | Identify affected services, start feature flow |
| `/sp.pdlc-tasks` | Azure DevOps MCP | Create sub-tasks for each service |
| `/sp.pdlc-wiki` | SpecLoom + Azure DevOps MCP | Generate BRD/ARD/EDR → Git → Wiki |
| `/sp.pdlc-verify` | SpecLoom | Check spec drift before PR |
| `/sp.pdlc-pr` | SpecLoom + Azure DevOps MCP | Verify specs, create PR, link work items |
| `/sp.pdlc-scan` | pdlc-scans MCP | Run SonarQube + BlackDuck |
| `/sp.pdlc-loop` | pdlc-scans MCP | Scan-fix-rescan cycle |
| `/sp.pdlc-index` | pdlc-rag MCP | Index code for RAG |
| `/sp.pdlc-patterns` | pdlc-rag MCP | Extract coding patterns |
| `/sp.pdlc-fix` | Copilot directly | Auto-fix scan findings |
| `/sp.pdlc-docs` | SpecLoom + Copilot | Generate code documentation |
| `/sp.pdlc-onboard` | Copilot directly | New developer onboarding guide |
| `/sp.pdlc-registry` | Copilot directly | View/update service registry |

---

## Glossary

| Term | What It Means |
|------|--------------|
| **SpecLoom** | Deterministic spec compiler — structured BRD/ARD/EDR, drift detection, CI gates. `npm install -g specloom` |
| **MCP** | Model Context Protocol — lets Copilot call external tools (APIs, databases, etc.) |
| **spec-kit-plus** | Enhanced fork of GitHub's SpecKit. `pip install specifyplus` |
| **Azure PAT** | Personal Access Token — authenticates the Azure DevOps MCP |
| **RAG** | Retrieval-Augmented Generation — search code index for relevant snippets |
| **Ollama** | Runs AI models locally (free, private) — used for code embeddings |
| **Spec drift** | When code changes without updating specs, or vice versa. SpecLoom detects this. |

---

## Setup (~15 Minutes)

### Step 1: Install SpecLoom

```bash
npm install -g specloom
specloom --version
```

### Step 2: Install spec-kit-plus

```bash
pip install specifyplus
sp check
```

### Step 3: Install PDLC

```bash
pip install pdlc-ai
```

Or from source:
```bash
git clone https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/pdlc-ai
cd pdlc-ai
pip install -e .
```

### Step 4: Install Ollama (for RAG — local, free)

```bash
# Download from https://ollama.ai, then:
ollama pull nomic-embed-text
```

### Step 5: Verify Azure DevOps MCP

You should already have Azure DevOps MCP connected to Copilot. Verify by opening Copilot Chat in Visual Studio, switching to **Agent mode**, and asking: "List my Azure DevOps projects."

If not connected, add to `.mcp.json`:
```json
{
  "servers": {
    "azure-devops": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@azure-devops/mcp", "YOUR_ORG", "-d", "core", "work", "work-items", "wiki", "repositories"]
    }
  }
}
```

### Step 6: Initialize PDLC in your project

```bash
cd your-project-repo
pdlc init --project YOUR_PROJECT --org-url https://dev.azure.com/YOUR_ORG
```

This creates:
- `.pdlc/config.yaml` — configuration
- `.pdlc/service-registry.yaml` — service registry
- `.specify/templates/commands/pdlc-*.md` — 13 slash commands
- `.mcp.json` — pdlc-scans + pdlc-rag MCP servers
- `specs/` — SpecLoom workspace (via `specloom init`)
- `.github/copilot-instructions.md` — SpecLoom protocol for Copilot

### Step 7: Discover services (microservices mode)

```bash
pdlc discover --auto
```

Edit `.pdlc/service-registry.yaml` to add descriptions, APIs, and patterns.

### Step 8: Enable MCP servers in Copilot

1. Open Visual Studio
2. Open Copilot Chat, switch to **Agent mode**
3. Click the **Tools icon** (wrench)
4. Find **pdlc-scans** and **pdlc-rag** in the tool picker
5. **Enable** both servers and their tools

### Step 9: Commit setup files

```bash
git add .pdlc/ .specify/ .mcp.json specs/ docs/
git commit -m "Initialize AI-PDLC with SpecLoom"
git push
```

Now every developer who clones this repo gets the commands, MCP config, and SpecLoom workspace automatically.

---

## Daily Workflow

### New User Story

Open Copilot Chat (Agent mode) in Visual Studio:

```
 1. /sp.pdlc-analyze
    "Analyze story #12345 — which services are affected?"
    → Fetches story from Azure DevOps MCP
    → Shows: auth-service (PRIMARY), notification-service (SECONDARY)
    → Starts SpecLoom feature flow

 2. /sp.pdlc-tasks
    → Creates sub-tasks in Azure DevOps

 3. /sp.pdlc-wiki
    → Generates BRD + ARD + EDR as SpecLoom spec blocks
    → Saves to specs/ (Git — source of truth)
    → Publishes to Azure DevOps Wiki (for PMs/BAs)

 4. Open auth-service in Visual Studio

 5. /sp.specify        → Define requirements (spec-kit-plus built-in)
 6. /sp.clarify        → Clarify gaps (spec-kit-plus built-in)
 7. /sp.plan           → Technical plan (spec-kit-plus built-in)
 8. /sp.tasks          → Break into tasks (spec-kit-plus built-in)
 9. /sp.implement      → Generate code (spec-kit-plus built-in)

10. /sp.pdlc-loop
    → Scans with pdlc-scans MCP
    → Copilot fixes issues
    → Rescans, up to 3x

11. /sp.pdlc-docs      → Generate docs (with SpecLoom traceability)

12. /sp.pdlc-verify    → Check no spec drift before PR

13. /sp.pdlc-pr
    → Verifies specs, creates PR, links work item
```

### Brownfield (Existing Service)

```
/sp.pdlc-index     → Index codebase into ChromaDB
/sp.pdlc-patterns  → Extract coding patterns as guardrails
/sp.pdlc-onboard   → Generate onboarding guide
/sp.pdlc-docs      → Generate code documentation

Then follow the standard workflow above.
```

---

## Command Reference

### Terminal Commands (one-time setup)

| Command | What It Does |
|---------|-------------|
| `npm install -g specloom` | Install SpecLoom globally |
| `pip install pdlc-ai` | Install PDLC (includes MCP servers + slash commands) |
| `pdlc init` | Initialize PDLC + SpecLoom + install commands + configure MCP |
| `pdlc discover --auto` | Auto-discover repos from Azure DevOps |
| `pdlc add-service` | Register a microservice |
| `pdlc index` | Index code into ChromaDB |
| `pdlc install-commands` | Copy /sp.pdlc-* commands into a service repo |
| `pdlc status` | Show configuration |

### SpecLoom Commands (run in terminal or by Copilot)

| Command | What It Does |
|---------|-------------|
| `specloom flow start "..."` | Start a new feature with requirement |
| `specloom flow status` | See current feature stage |
| `specloom flow approve` | Approve current stage, advance to next |
| `specloom compile --task ID` | Compile minimal context bundle (~370 tokens) |
| `specloom verify` | Drift gate — exit 1 if specs ≠ code |
| `specloom lint` | Spec quality gate — missing acceptance criteria, etc. |
| `specloom export` | Generate formatted docs from specs |

### MCP Servers

| Server | Tools | Purpose |
|--------|-------|---------|
| `azure-devops` | `wit_work_item_write`, `wiki_upsert_page`, etc. | Work items, wiki, PRs |
| `pdlc-scans` | `sonarqube_scan`, `blackduck_scan`, `scan_all` | Code quality + security |
| `pdlc-rag` | `index_repository`, `search_code`, `get_coding_patterns` | Code indexing + RAG |

### Slash Commands (in Copilot Chat)

**spec-kit-plus built-in:**
`/sp.constitution` · `/sp.specify` · `/sp.clarify` · `/sp.plan` · `/sp.tasks` · `/sp.implement` · `/sp.analyze` · `/sp.checklist`

**PDLC custom (SpecLoom + MCP):**
`/sp.pdlc-analyze` · `/sp.pdlc-wiki` · `/sp.pdlc-verify` · `/sp.pdlc-pr`

**PDLC custom (MCP only):**
`/sp.pdlc-tasks` · `/sp.pdlc-scan` · `/sp.pdlc-loop` · `/sp.pdlc-index` · `/sp.pdlc-patterns`

**PDLC custom (Copilot directly):**
`/sp.pdlc-fix` · `/sp.pdlc-docs` · `/sp.pdlc-onboard` · `/sp.pdlc-registry`

---

## CI Integration

Add to your CI pipeline to enforce spec quality:

```yaml
# Azure Pipelines example
- script: npx specloom lint --format github
  displayName: 'SpecLoom: Spec Quality Gate'

- script: npx specloom verify --format github
  displayName: 'SpecLoom: Drift Detection Gate'
```

Both commands exit with code 1 on findings, blocking the PR if specs are out of sync.
