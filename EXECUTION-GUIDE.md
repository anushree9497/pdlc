# AI-PDLC Execution Guide

## One-Time Setup (per developer machine)

```bash
# 1. Clone the pdlc repo
git clone <pdlc-repo-url>
cd pdlc

# 2. Install the CLI (with RAG support if Ollama is available)
pip install -e ".[rag]"      # with RAG
# or
pip install -e .              # without RAG

# 3. Install optional tools
pdlc setup                    # installs Open Code Review, Ollama model

# Windows: if 'pdlc' not recognized, use 'python -m pdlc' everywhere
```

---

# Scenario 1: Standalone / Independent Project

One repo, one service. Everything happens in one place.

## Setup (one time per project)

```bash
cd C:\repos\my-service
pdlc init --project MyProject --org-url https://dev.azure.com/ORG --mode standalone
pdlc configure-scans          # set SonarQube + BlackDuck credentials

# Commit the setup
git add .github/ .pdlc/ .mcp.json .env.example specs/ plans/ docs/
git commit -m "Add AI-PDLC setup"
```

## Manual Flow (step by step)

Open project in Visual Studio → Copilot Chat (Agent mode) → type `/`

```
Step 1:  /pdlc-guardrails                          ← define coding rules (brownfield)
Step 2:  /pdlc-wiki "User password reset feature"   ← generates BRD + ARD + EDR drafts
         Review specs/stories/<id>/BRD-*.md, ARD-*.md, EDR-*.md
Step 3:  /pdlc-approve                              ← approve docs after review
Step 4:  /pdlc-specify                              ← define requirements from BRD
Step 5:  /pdlc-plan                                 ← technical plan with guardrails
Step 6:  /pdlc-implement                            ← generate code
Step 7:  /pdlc-test                                 ← generate tests from BRD criteria
Step 8:  /pdlc-review                               ← AI code review
Step 9:  /pdlc-loop                                 ← scan-fix loop (SonarQube + BlackDuck)
Step 10: /pdlc-pr                                   ← create PR (checks all gates)
```

## Automated Flow (one command)

```
/pdlc-ship "As a user I want to reset my password"
```

Pipeline runs:
1. Analyze → Generate BRD + ARD + EDR
2. **⏸️ STOPS** → review docs → run `/pdlc-approve`
3. Re-run: `/pdlc-ship "password reset" --approved`
4. Specify → Plan → Implement → Test → Quality Loop → PR (fully automated)

## Hotfix (skip docs)

```
/pdlc-ship Story #12345 --hotfix
```

Minimal: implement → test → scan → PR. No BRD/ARD/EDR.

---

# Scenario 2: Microservices with Orchestration

Multiple services in different repos. Orchestration repo coordinates.

## Setup — Orchestration Repo (one time)

```bash
cd C:\repos\orchestration
pdlc init --project MyProject --org-url https://dev.azure.com/ORG --mode microservices
pdlc configure-scans

# Register services
pdlc add-service --name auth-service --repo-url https://dev.azure.com/ORG/PROJECT/_git/auth-service --local-path C:\repos\auth-service
pdlc add-service --name notification-service --repo-url https://dev.azure.com/ORG/PROJECT/_git/notification-service --local-path C:\repos\notification-service

pdlc status    # verify

git add .github/ .pdlc/ .mcp.json .env.example specs/
git commit -m "Add AI-PDLC setup"
```

## Setup — Each Service Repo (one time)

```bash
cd C:\repos\auth-service
pdlc install-commands         # copies /pdlc-* prompts to .github/prompts/
pdlc configure-scans          # set scan credentials

git add .github/ .mcp.json .env.example
git commit -m "Add PDLC prompts"
```

Or let `pdlc open-service` do it automatically (see Step 4 below).

## Execution — Manual Flow

### In Orchestration Repo (Visual Studio → Copilot Chat)

```
Step 1: /pdlc-analyze Story #12345          ← identify affected services
Step 2: /pdlc-wiki                           ← generate BRD + ARD (NOT EDR yet)
        Review specs/stories/12345/BRD-12345.md, ARD-12345.md
Step 3: /pdlc-approve                        ← approve BRD + ARD
Step 4: /pdlc-tasks                          ← create Azure DevOps tasks + open services
```

Step 4 runs `pdlc open-service` for each affected service, which:
- Clones the service repo (if not already)
- Copies BRD + ARD to the service
- Installs prompts + MCP config
- Opens in Visual Studio

### In Each Service Repo (Visual Studio → Copilot Chat)

```
Step 5:  /pdlc-guardrails                    ← extract patterns from THIS service's code
Step 6:  /pdlc-wiki                           ← generate EDR (sees actual code now)
         Review specs/stories/12345/EDR-12345-auth-service.md
Step 7:  /pdlc-approve --doc EDR              ← approve EDR
Step 8:  /pdlc-specify                        ← requirements from BRD
Step 9:  /pdlc-plan                           ← plan with ARD/EDR guardrails
Step 10: /pdlc-implement                      ← generate code
Step 11: /pdlc-test                           ← generate tests
Step 12: /pdlc-review                         ← AI code review
Step 13: /pdlc-loop                           ← scan-fix loop
Step 14: /pdlc-pr                             ← create PR
```

Repeat Steps 5-14 for each affected service.

## Execution — Automated Flow

### In Orchestration Repo

```
/pdlc-ship Story #12345
```

Runs Phase 1 → generates BRD + ARD → **STOPS for review**.

```
/pdlc-approve
```

Then it creates tasks and sets up service repos.

### In Each Service Repo

```
/pdlc-ship Story #12345
```

Generates EDR → **STOPS for review**.

```
/pdlc-approve --doc EDR
/pdlc-ship Story #12345 --approved
```

Runs Phase 2-4 automatically → specify → plan → implement → test → quality → PR.

---

# Scenario 3: Microservices WITHOUT Orchestration

Same as Scenario 2, but no central orchestration repo. Each service is independent.

## Setup (per service)

```bash
cd C:\repos\auth-service
pdlc init --project MyProject --org-url https://dev.azure.com/ORG --mode standalone
pdlc configure-scans
```

## Execution

Same as Scenario 1 (Standalone). Each service runs the full pipeline independently.

The only difference: no automatic service discovery or task creation across repos. Developers manually decide which services to update.

---

# Where Things Live

```
my-service/
├── .github/
│   └── prompts/                    ← Copilot slash commands (type / to use)
│       ├── pdlc-ship.prompt.md
│       ├── pdlc-wiki.prompt.md
│       ├── pdlc-approve.prompt.md
│       └── ... (20+ commands)
├── .pdlc/
│   ├── config.yaml                 ← project config (mode, org URL)
│   ├── service-registry.yaml       ← registered microservices
│   ├── guardrails.yaml             ← coding rules (enforced by /pdlc-plan, /pdlc-implement)
│   ├── patterns.yaml               ← extracted code patterns
│   ├── pipeline-state.yaml         ← current pipeline state (for resume)
│   ├── compiled-context.md         ← compiled story context (token optimization)
│   ├── scans/                      ← scan results (git-ignored)
│   └── index/                      ← ChromaDB index (git-ignored)
├── .mcp.json                       ← MCP server config for Copilot
├── .env                            ← secrets: scan tokens (git-ignored)
├── .env.example                    ← template for .env
├── specs/
│   ├── stories/
│   │   ├── 12345/                  ← per-story docs
│   │   │   ├── BRD-12345.md
│   │   │   ├── ARD-12345.md
│   │   │   └── EDR-12345-auth-service.md
│   │   └── 12400/
│   │       └── ...
│   ├── BRD-master.md               ← living master (appended on approval)
│   ├── ARD-master.md
│   └── EDR-master.md
├── plans/                          ← technical plans
├── docs/                           ← generated documentation
│   ├── SERVICE-OVERVIEW.md
│   ├── API-REFERENCE.md
│   ├── DATA-MODELS.md
│   └── ONBOARDING.md
└── src/                            ← your code
```

# CLI Commands Reference

| Command | What it does |
|---------|-------------|
| `pdlc init` | Initialize PDLC in a project |
| `pdlc setup` | Install dependencies (OCR, Ollama) |
| `pdlc install-commands` | Copy prompt files to .github/prompts/ |
| `pdlc configure-scans` | Set SonarQube/BlackDuck credentials |
| `pdlc discover --auto` | Find repos from Azure DevOps |
| `pdlc add-service` | Register a microservice |
| `pdlc open-service` | Clone, set up, and open a service |
| `pdlc index` | Index code for RAG (needs Ollama) |
| `pdlc compile` | Compile story context (token optimization) |
| `pdlc verify` | Check spec drift |
| `pdlc pipeline-status` | Show current pipeline state |
| `pdlc status` | Show full PDLC status |

# Copilot Commands Reference

| Command | Phase | What it does |
|---------|-------|-------------|
| `/pdlc-ship` | All | Full automated pipeline (story → PR) |
| `/pdlc-analyze` | 1 | Identify affected services |
| `/pdlc-tasks` | 1 | Create Azure DevOps tasks |
| `/pdlc-wiki` | 1 | Generate BRD/ARD/EDR drafts |
| `/pdlc-approve` | 1 | Approve docs → unlock coding |
| `/pdlc-guardrails` | 1 | Define coding rules |
| `/pdlc-specify` | 2 | Define requirements from BRD |
| `/pdlc-plan` | 2 | Technical plan with guardrails |
| `/pdlc-implement` | 2 | Generate code |
| `/pdlc-test` | 3 | Generate tests from BRD |
| `/pdlc-review` | 3 | AI code review |
| `/pdlc-loop` | 3 | Quality loop (review + scans) |
| `/pdlc-verify` | 3 | Check spec drift |
| `/pdlc-pr` | 4 | Create PR with gates |
| `/pdlc-scan` | Util | Run SonarQube + BlackDuck |
| `/pdlc-fix` | Util | Auto-fix scan findings |
| `/pdlc-index` | Util | Index code for RAG |
| `/pdlc-patterns` | Util | Extract coding patterns |
| `/pdlc-docs` | Util | Generate code documentation |
| `/pdlc-onboard` | Util | New developer guide |
