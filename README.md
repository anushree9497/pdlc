# AI-PDLC

Automated product development lifecycle for .NET microservices with Azure DevOps.

Generates BRD/ARD/EDR documents, enforces coding guardrails, writes code, runs tests, scans for issues, and creates PRs — all from GitHub Copilot Chat in Visual Studio.

## How It Works

```
User Story → BRD/ARD/EDR (reviewed) → Code → Tests → Scans → PR
```

1. You provide a user story
2. AI generates design docs (BRD, ARD, EDR) — **you review and approve**
3. AI writes code following your guardrails and approved design
4. AI generates tests from BRD acceptance criteria
5. AI reviews code, runs SonarQube/BlackDuck scans, fixes findings
6. AI creates a PR with all gates passing

## Quick Start

### Install (one time per machine)

```bash
cd pdlc
pip install -e ".[rag]"    # with RAG support (needs Ollama)
# or
pip install -e .             # without RAG

pdlc setup                   # installs Open Code Review
```

> Windows: if `pdlc` is not recognized, use `python -m pdlc` everywhere.

### Initialize a project

```bash
cd your-service-repo
pdlc init --project MyProject --org-url https://dev.azure.com/ORG --mode standalone
pdlc configure-scans         # set SonarQube/BlackDuck credentials
```

### Use in Copilot Chat

Open project in Visual Studio → Copilot Chat (Agent mode) → type `/`

You'll see all `pdlc-*` commands. Start with:

```
/pdlc-guardrails                        # extract coding rules (brownfield)
/pdlc-ship "Add password reset"         # run the full pipeline
```

## Project Modes

| Mode | Use when |
|------|----------|
| `standalone` | Single repo / independent project |
| `microservices` | Multiple services with an orchestration repo |

## Commands

### Copilot Chat Commands (type `/` in Visual Studio)

| Command | Phase | Description |
|---------|-------|-------------|
| `/pdlc-ship` | All | Full automated pipeline: story → PR |
| `/pdlc-analyze` | 1 | Identify affected services |
| `/pdlc-wiki` | 1 | Generate BRD/ARD/EDR drafts |
| `/pdlc-approve` | 1 | Review + approve docs |
| `/pdlc-guardrails` | 1 | Define coding rules |
| `/pdlc-specify` | 2 | Define requirements from BRD |
| `/pdlc-plan` | 2 | Technical plan with guardrails |
| `/pdlc-implement` | 2 | Generate code |
| `/pdlc-test` | 3 | Generate tests from BRD |
| `/pdlc-review` | 3 | AI code review + auto-fix |
| `/pdlc-loop` | 3 | Quality loop (review + scans) |
| `/pdlc-pr` | 4 | Create PR with gates |
| `/pdlc-docs` | Util | Generate code documentation |
| `/pdlc-onboard` | Util | New developer guide |

### CLI Commands

```bash
pdlc init                 # initialize PDLC in a project
pdlc setup                # install dependencies
pdlc install-commands     # copy prompt files to .github/prompts/
pdlc configure-scans      # set scan credentials (saved to .env)
pdlc add-service          # register a microservice
pdlc discover --auto      # find repos from Azure DevOps
pdlc open-service          # clone + set up a service repo
pdlc index                # index code for RAG (needs Ollama)
pdlc compile              # compile story context (token optimization)
pdlc verify               # check spec drift
pdlc pipeline-status      # show current pipeline state
pdlc status               # show full PDLC status
```

## Architecture

```
Visual Studio + GitHub Copilot
    │
    ├── .github/prompts/pdlc-*.prompt.md    ← slash commands
    │
    ├── Azure DevOps MCP (your existing)     ← boards, wiki, PRs
    ├── pdlc-scans MCP server                ← SonarQube + BlackDuck
    └── pdlc-rag MCP server (optional)       ← code indexing + search
```

| Component | What it does |
|-----------|-------------|
| `pdlc` CLI | Project setup, service management, utilities |
| `.github/prompts/` | 21 Copilot prompt files (the slash commands) |
| `pdlc-scans` MCP | Runs SonarQube + BlackDuck via API |
| `pdlc-rag` MCP | Indexes code, retrieves relevant context (reduces tokens ~95%) |
| Azure DevOps MCP | Boards, wiki, PRs (your existing connection) |
| Open Code Review | AI code review by Alibaba (local CLI tool) |

## Stack

| Tool | Purpose | Required |
|------|---------|----------|
| GitHub Copilot | Code generation, planning | Yes (licensed) |
| Azure DevOps MCP | Boards, wiki, PRs | Yes (your existing) |
| Open Code Review | AI code review | Yes (free, npm) |
| SonarQube | Code quality scans | Optional (licensed) |
| BlackDuck | Security/license scans | Optional (licensed) |
| Ollama | Local embeddings for RAG | Optional (free) |
| LlamaIndex + ChromaDB | RAG pipeline | Optional (free) |

## File Structure

```
your-project/
├── .github/prompts/        ← Copilot commands
├── .pdlc/
│   ├── config.yaml         ← project config
│   ├── guardrails.yaml     ← coding rules
│   ├── pipeline-state.yaml ← pipeline state (for resume)
│   └── service-registry.yaml
├── .mcp.json               ← MCP server config
├── .env                    ← secrets (git-ignored)
├── specs/
│   ├── stories/12345/      ← per-story BRD/ARD/EDR
│   ├── BRD-master.md       ← living master docs
│   ├── ARD-master.md
│   └── EDR-master.md
├── plans/                  ← technical plans
└── docs/                   ← generated documentation
```

## Documentation

- [EXECUTION-GUIDE.md](EXECUTION-GUIDE.md) — Step-by-step instructions for all scenarios

## License

MIT
