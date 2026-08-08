# AI-PDLC Implementation Guide
## Greenfield vs Brownfield Projects

---

## Quick Comparison

| Aspect | Greenfield (New Project) | Brownfield (Existing Project) |
|--------|------------------------|-------------------------------|
| Starting point | Zero code, clean slate | Existing codebase, possibly undocumented |
| Biggest challenge | Getting architecture right from the start | Understanding what already exists |
| First step | Requirements gathering | Codebase discovery + documentation |
| AI risk | Over-engineering, wrong abstractions | Breaking existing patterns, regressions |
| Service registry | Created from design decisions | Reverse-engineered from existing code |
| Phase effort split | Equal across phases | Phase 0 (discovery) is the heaviest |
| Time to first value | Faster (no legacy to learn) | Slower (must index + document first) |

---

# PART 1: GREENFIELD (New Project)

## Overview

Starting fresh. No existing code, no legacy constraints. The AI-PDLC flow runs end-to-end from requirements to code.

## The Flow

```
Stakeholder Idea
    ↓
Phase 1: Requirements → BRD, FRD, User Stories
    ↓
Phase 2: Design → ARD, EDR, HLD, LLD, API Contracts
    ↓
Phase 3: Coding → Spec → Code → Tests → PR
    ↓
Phase 4: Testing (future)
    ↓
Phase 5: Deployment (future)
```

---

### Step 1: Set Up the Orchestration Repo

```bash
# Create the orchestration repo in Azure DevOps
pdlc init --project "MyNewProduct" --type greenfield
```

This scaffolds:

```
orchestration-repo/
├── pdlc                           # CLI entry point
├── config/
│   ├── service-registry.yaml      # Empty — will be populated in Phase 2
│   ├── llm-config.yaml            # Model routing config
│   ├── azure-devops.yaml          # Org, project, PAT
│   └── guardrails.yaml            # Coding standards, forbidden patterns
├── templates/
│   ├── brd-template.md            # BRD structure template
│   ├── frd-template.md            # FRD structure template
│   ├── ard-template.md            # ARD structure template
│   ├── edr-template.md            # EDR structure template
│   ├── hld-template.md            # HLD structure template
│   ├── lld-template.md            # LLD structure template
│   └── user-story-template.md     # User Story format
├── agents/
│   ├── requirements_agent.py
│   ├── design_agent.py
│   └── coding_agent.py
├── integrations/
│   ├── azure_devops.py
│   ├── sonarqube.py
│   └── blackduck.py
├── rag/
│   ├── indexer.py
│   └── retriever.py
└── requirements.txt
```

---

### Step 2: Phase 1 — Requirements Gathering

```bash
pdlc requirements --input "stakeholder-notes.md"
```

**What happens:**

```
┌──────────────────────────────────────────────────────────┐
│ INPUT                                                     │
│ • Stakeholder notes / meeting transcripts / emails        │
│ • Product vision document                                 │
│ • Competitor analysis (optional)                          │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ AI REQUIREMENTS AGENT                                     │
│                                                           │
│ 1. Parse and understand stakeholder input                 │
│ 2. Ask clarifying questions (interactive mode)            │
│ 3. Generate BRD                                           │
│    • Business objectives                                  │
│    • Scope (in-scope / out-of-scope)                     │
│    • Success metrics / KPIs                               │
│    • Constraints and assumptions                          │
│    • Stakeholders and roles                               │
│                                                           │
│ 4. Generate FRD                                           │
│    • Functional requirements (EARS notation)              │
│    • Use cases with flows                                 │
│    • Business rules                                       │
│    • Data requirements                                    │
│    • Integration points                                   │
│                                                           │
│ 5. Generate NFR Document                                  │
│    • Performance targets                                  │
│    • Security requirements                                │
│    • Scalability needs                                    │
│    • Compliance requirements                              │
│                                                           │
│ 6. Generate User Stories                                  │
│    • Epics → Features → Stories                           │
│    • Acceptance criteria per story                        │
│    • Priority and sizing suggestions                      │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ OUTPUT                                                    │
│ • BRD published to Azure DevOps Wiki                     │
│ • FRD published to Azure DevOps Wiki                     │
│ • NFR Doc published to Azure DevOps Wiki                 │
│ • User Stories created in Azure DevOps Boards            │
│ • All linked: Stories ↔ Wiki pages                       │
│                                                           │
│ 🔒 GATE: Human reviews and approves before Phase 2      │
└──────────────────────────────────────────────────────────┘
```

**Greenfield-specific advantage:** No legacy constraints. The AI can freely define the scope and structure.

---

### Step 3: Phase 2 — Design & Architecture

```bash
pdlc design --project "MyNewProduct"
```

**What happens:**

```
┌──────────────────────────────────────────────────────────┐
│ INPUT                                                     │
│ • Approved BRD + FRD + NFR Doc from Phase 1              │
│ • Tech stack preferences (from guardrails.yaml)           │
│ • Team capabilities / constraints                         │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ AI DESIGN AGENT                                           │
│                                                           │
│ 1. Identify microservice boundaries                       │
│    • Domain-driven design (bounded contexts)              │
│    • Data ownership per service                           │
│    • Communication patterns (sync/async)                  │
│                                                           │
│ 2. Generate ARD                                           │
│    • System architecture decisions                        │
│    • Tech stack selection with rationale                   │
│    • Infrastructure requirements                          │
│    • Cross-cutting concerns (auth, logging, monitoring)   │
│                                                           │
│ 3. Generate EDR (per major decision)                      │
│    • Decision: What was decided                           │
│    • Context: Why this decision was needed                │
│    • Alternatives: What else was considered               │
│    • Trade-offs: Pros/cons of chosen approach             │
│    • Consequences: What this means going forward          │
│                                                           │
│ 4. Generate HLD                                           │
│    • Component diagram (Mermaid)                          │
│    • Data flow diagram                                    │
│    • Service interaction diagram                          │
│    • Infrastructure topology                              │
│                                                           │
│ 5. Generate LLD (per microservice)                        │
│    • Class/module diagrams                                │
│    • Sequence diagrams for key flows                      │
│    • Database schema                                      │
│    • API contract (OpenAPI spec)                          │
│                                                           │
│ 6. ★ POPULATE SERVICE REGISTRY ★                         │
│    • Auto-generate service-registry.yaml                  │
│    • Each service: repo name, tech stack, APIs, deps      │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ OUTPUT                                                    │
│ • ARD, EDR, HLD, LLD → Azure DevOps Wiki                │
│ • OpenAPI specs per service → stored in orch repo        │
│ • Service registry populated                             │
│ • Mermaid diagrams rendered in Wiki                      │
│ • ★ Repos created in Azure DevOps (empty, scaffolded) ★ │
│                                                           │
│ 🔒 GATE: Architect reviews and approves before Phase 3  │
└──────────────────────────────────────────────────────────┘
```

**Greenfield-specific:** The design agent also creates the Azure DevOps repos for each microservice and scaffolds them with:
- Project structure (src, tests, docs)
- CI/CD pipeline template
- `.github/copilot-instructions.md`
- OpenSpec / SpecD initialization
- `README.md` with service overview
- Guardrails files (linting config, architecture rules)

---

### Step 4: Phase 3 — Coding

```bash
# Analyze a user story, create sub-tasks, generate code
pdlc execute --story 4521
```

**What happens (same as discussed earlier):**

```
Analyze story → Identify services → Create sub-tasks
    ↓
For each service:
    Clone repo → Open VS Code → Generate spec → Review
    → Generate code + tests → SonarQube + BlackDuck scan
    → Fix findings loop → Create PR
```

**Greenfield-specific advantage:** First stories generate foundational code (project setup, base classes, shared libraries). The AI can establish patterns that all subsequent code follows.

**Recommended first stories for greenfield:**
1. "Set up project scaffolding" — base structure, CI/CD, linting
2. "Implement health check endpoint" — proves the service runs
3. "Implement authentication flow" — establishes security patterns
4. Then actual business features

---

### Greenfield Complete Flow — End to End

```
Week 1    ┌─────────────────────────────────┐
          │ Set up orchestration repo        │
          │ Configure Azure DevOps, LLMs     │
          └──────────────┬──────────────────┘
                         ↓
Week 2    ┌─────────────────────────────────┐
          │ Phase 1: Requirements            │
          │ Stakeholder input → BRD/FRD      │
          │ → User Stories in Azure DevOps   │
          │ → Human review & approval        │
          └──────────────┬──────────────────┘
                         ↓
Week 3    ┌─────────────────────────────────┐
          │ Phase 2: Design                  │
          │ ARD/EDR/HLD/LLD generated        │
          │ Service registry populated       │
          │ Repos created & scaffolded       │
          │ → Architect review & approval    │
          └──────────────┬──────────────────┘
                         ↓
Week 4+   ┌─────────────────────────────────┐
          │ Phase 3: Sprint-based coding     │
          │ Pick story → pdlc execute        │
          │ → Spec → Review → Code → PR     │
          │ → SonarQube/BlackDuck loop       │
          │ (repeats every sprint)           │
          └─────────────────────────────────┘
```

---
---

# PART 2: BROWNFIELD (Existing Project)

## Overview

Existing codebase. Possibly undocumented. Legacy patterns. Tribal knowledge. The AI-PDLC must first **understand** what exists before it can safely change anything.

**The critical difference:** Brownfield needs a **Phase 0 — Discovery & Documentation** before the regular PDLC phases can work.

## The Flow

```
★ Phase 0: Discovery (BROWNFIELD ONLY) ★
    ↓
Existing Code → Indexed → Documented → Service Registry Built
    ↓
Phase 1: Requirements (new features/changes)
    ↓
Phase 2: Design (respecting existing architecture)
    ↓
Phase 3: Coding (fitting into existing patterns)
```

---

### Step 1: Phase 0 — Codebase Discovery & Documentation

This is the **most critical phase** for brownfield. Without it, the AI will hallucinate patterns, break conventions, and create inconsistent code.

```bash
pdlc discover --repos "https://dev.azure.com/org/project/_git/auth-service,
                        https://dev.azure.com/org/project/_git/user-service,
                        https://dev.azure.com/org/project/_git/notification-service"
```

**What happens:**

```
┌──────────────────────────────────────────────────────────┐
│ PHASE 0a: REPO SCANNING                                  │
│                                                           │
│ For each microservice repo:                               │
│                                                           │
│ 1. Clone the repo                                         │
│ 2. Analyze project structure                              │
│    • Language, framework, build tool                      │
│    • Directory layout and conventions                     │
│    • Dependency list (package.json, csproj, pom.xml)     │
│                                                           │
│ 3. Identify patterns                                      │
│    • Architecture pattern (MVC, Clean Architecture, etc.) │
│    • Naming conventions (camelCase, PascalCase)          │
│    • Error handling patterns                              │
│    • Logging approach                                     │
│    • Testing framework and patterns                       │
│    • Data access pattern (ORM, raw SQL, repository)      │
│                                                           │
│ 4. Extract API surface                                    │
│    • Endpoints (controllers/routes)                      │
│    • Request/response models                             │
│    • Authentication/authorization patterns               │
│    • Inter-service calls (what this service consumes)    │
│                                                           │
│ 5. Extract data models                                    │
│    • Database schemas / migrations                        │
│    • Entity definitions                                  │
│    • Relationships                                        │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 0b: DOCUMENTATION GENERATION                        │
│                                                           │
│ For each microservice:                                    │
│                                                           │
│ 1. Generate Service Overview README                       │
│    • Purpose and responsibility                           │
│    • Tech stack                                           │
│    • How to run locally                                   │
│    • Key entry points                                     │
│                                                           │
│ 2. Generate API Documentation                             │
│    • OpenAPI spec reverse-engineered from code            │
│    • Request/response examples                            │
│    • Authentication requirements                          │
│                                                           │
│ 3. Generate Architecture Summary                          │
│    • Layer diagram                                        │
│    • Key classes and their responsibilities               │
│    • Data flow through the service                        │
│                                                           │
│ 4. Generate Coding Conventions Doc                        │
│    • Extracted patterns (not prescribed, discovered)      │
│    • "This repo uses X pattern for Y"                    │
│    • Used to constrain future AI code generation          │
│                                                           │
│ 5. Identify Tech Debt & Risks                             │
│    • Outdated dependencies                                │
│    • Missing tests                                        │
│    • Security concerns                                    │
│    • Code duplication                                     │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 0c: SERVICE REGISTRY CONSTRUCTION                   │
│                                                           │
│ Auto-generate service-registry.yaml from discovered data: │
│                                                           │
│ services:                                                 │
│   auth-service:                                           │
│     repo: https://dev.azure.com/org/project/_git/auth-svc│
│     tech: dotnet-8                                        │
│     framework: clean-architecture                         │
│     patterns:                                             │
│       architecture: CQRS + MediatR                        │
│       data_access: Entity Framework + Repository          │
│       validation: FluentValidation                        │
│       error_handling: ProblemDetails middleware            │
│       testing: xUnit + Moq                                │
│     exposes:                                              │
│       - POST /api/auth/login                              │
│       - POST /api/auth/register                           │
│       - GET  /api/auth/verify-token                       │
│     consumes:                                             │
│       - user-service: GET /api/users/{id}                 │
│       - notification-service: POST /api/notifications     │
│     database: PostgreSQL (users, tokens, sessions)        │
│     tech_debt:                                            │
│       - 12 outdated NuGet packages                        │
│       - 0% test coverage on TokenService                  │
│       - No API versioning                                 │
│                                                           │
│   user-service:                                           │
│     ... (same structure)                                  │
│                                                           │
│   notification-service:                                   │
│     ... (same structure)                                  │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 0d: RAG INDEX CONSTRUCTION                          │
│                                                           │
│ Index each repo into LlamaIndex:                          │
│ • Code files → chunked and embedded                      │
│ • Generated docs → chunked and embedded                  │
│ • API specs → structured metadata                         │
│ • Patterns doc → high-priority retrieval                  │
│                                                           │
│ Store in vector DB (ChromaDB/Qdrant)                      │
│ One collection per service (isolated, token-efficient)    │
└────────────────────────┬─────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│ OUTPUT                                                    │
│ • Service registry (machine-readable)                    │
│ • Per-service documentation → Azure DevOps Wiki          │
│ • Per-service copilot-instructions.md in each repo       │
│ • RAG index ready for all future phases                   │
│ • Tech debt backlog → Azure DevOps Boards                │
│                                                           │
│ 🔒 GATE: Team reviews generated docs for accuracy        │
│    (critical — wrong docs = wrong future code)           │
└──────────────────────────────────────────────────────────┘
```

---

### Step 2: Phase 1 — Requirements (Brownfield)

Same command, different context:

```bash
pdlc requirements --input "new-feature-request.md"
```

**Key difference from greenfield:** The AI now has RAG context of the existing system. It can:
- Reference existing capabilities ("System already has X, this extends it")
- Identify conflicts ("This requirement contradicts current behavior of Y")
- Flag dependencies ("This requires changes to auth-service and user-service")
- Estimate impact ("This touches 3 services and 2 databases")

```
┌──────────────────────────────────────────────────────────┐
│ BROWNFIELD ADDITIONS TO PHASE 1                           │
│                                                           │
│ Standard BRD/FRD/User Story generation                    │
│    +                                                      │
│ ★ Impact Analysis ★                                      │
│ • Which existing services are affected?                   │
│ • What existing APIs need to change?                     │
│ • Are there breaking changes?                             │
│ • What existing tests might break?                        │
│                                                           │
│ ★ Gap Analysis ★                                         │
│ • What already exists that can be reused?                 │
│ • What needs to be modified vs. built new?               │
│ • Are there tech debt items that block this feature?     │
│                                                           │
│ Output includes:                                          │
│ • BRD with "Current State" section                       │
│ • FRD with "Changes to Existing Behavior" section        │
│ • Impact assessment per service                           │
└──────────────────────────────────────────────────────────┘
```

---

### Step 3: Phase 2 — Design (Brownfield)

```bash
pdlc design --story 4521
```

**Key difference from greenfield:** The AI must design **within** the existing architecture, not from scratch.

```
┌──────────────────────────────────────────────────────────┐
│ BROWNFIELD ADDITIONS TO PHASE 2                           │
│                                                           │
│ ★ Constraint: Respect existing patterns ★                │
│ • If auth-service uses CQRS, new code must use CQRS     │
│ • If user-service uses Repository pattern, follow it     │
│ • Don't introduce a new ORM into a service using EF     │
│                                                           │
│ ★ EDR focuses on "change" not "create" ★                │
│ • Decision: Extend auth-service vs. create new service   │
│ • Context: auth-service already handles 12 endpoints    │
│ • Trade-off: Keeping it cohesive vs. service becoming    │
│   too large (single responsibility violation)            │
│                                                           │
│ ★ LLD includes "diff" view ★                            │
│ • Existing class diagram + proposed changes highlighted  │
│ • Existing API contract + new endpoints marked           │
│ • Database migration plan (not just schema)              │
│                                                           │
│ ★ Backward Compatibility Check ★                         │
│ • Are existing API consumers affected?                   │
│ • Is the database migration reversible?                  │
│ • Can this be deployed without downtime?                 │
└──────────────────────────────────────────────────────────┘
```

---

### Step 4: Phase 3 — Coding (Brownfield)

```bash
pdlc execute --story 4521
```

**Key differences from greenfield:**

```
┌──────────────────────────────────────────────────────────┐
│ BROWNFIELD ADDITIONS TO PHASE 3                           │
│                                                           │
│ ★ Pattern Matching ★                                     │
│ Before generating code, the coding agent:                 │
│ 1. Reads the patterns doc for the target service          │
│ 2. Finds the 3 most similar existing implementations     │
│    (e.g., "find existing endpoint that does CRUD")        │
│ 3. Uses those as few-shot examples for code generation   │
│                                                           │
│ ★ Spec File includes "modify" actions ★                  │
│ Greenfield spec:                                          │
│   - action: create                                        │
│     file: src/Controllers/PasswordResetController.cs      │
│                                                           │
│ Brownfield spec:                                          │
│   - action: modify                                        │
│     file: src/Controllers/AuthController.cs               │
│     changes:                                              │
│       - add method: ResetPassword                         │
│       - add dependency: IPasswordResetService             │
│   - action: create                                        │
│     file: src/Services/PasswordResetService.cs            │
│   - action: modify                                        │
│     file: src/DI/ServiceRegistration.cs                   │
│     changes:                                              │
│       - register: IPasswordResetService                   │
│                                                           │
│ ★ Regression Safety ★                                    │
│ • Run existing tests BEFORE making changes               │
│ • Run existing tests AFTER making changes                │
│ • If any existing test breaks → flag, don't auto-fix    │
│                                                           │
│ ★ Migration Awareness ★                                  │
│ • Generate database migration (not just schema)           │
│ • Migration must be additive (no dropping columns)       │
│ • Migration must be reversible (down migration)          │
└──────────────────────────────────────────────────────────┘
```

---

### Brownfield Complete Flow — End to End

```
Week 1-2  ┌─────────────────────────────────────────┐
          │ ★ Phase 0: Discovery ★                   │
          │ Scan all repos                           │
          │ Generate documentation                    │
          │ Build service registry                    │
          │ Create RAG index                          │
          │ → Team validates generated docs           │
          └──────────────────┬──────────────────────┘
                             ↓
Week 3    ┌─────────────────────────────────────────┐
          │ Phase 0 contd: Guardrails Setup          │
          │ Per-service copilot-instructions.md      │
          │ Per-service OpenSpec/SpecD init           │
          │ Coding conventions extracted & documented │
          │ Tech debt items → backlog                │
          └──────────────────┬──────────────────────┘
                             ↓
Week 4    ┌─────────────────────────────────────────┐
          │ Pilot: Pick ONE low-risk user story      │
          │ Run full Phase 1→2→3 flow                │
          │ Validate: Does AI-generated code match   │
          │ existing patterns? Is quality acceptable? │
          │ Tune prompts and guardrails              │
          └──────────────────┬──────────────────────┘
                             ↓
Week 5+   ┌─────────────────────────────────────────┐
          │ Production: Sprint-based execution        │
          │ New stories → pdlc execute               │
          │ AI generates within existing patterns     │
          │ SonarQube + BlackDuck loop                │
          │ Human review on every PR                  │
          └─────────────────────────────────────────┘
```

---
---

# PART 3: SIDE-BY-SIDE COMMANDS

| Scenario | Greenfield | Brownfield |
|----------|-----------|------------|
| **Initial setup** | `pdlc init --type greenfield` | `pdlc init --type brownfield` |
| **Discovery** | Not needed | `pdlc discover --repos <urls>` |
| **Document existing code** | Not needed | `pdlc document --repo <url>` |
| **Build service registry** | Auto-generated in Phase 2 | `pdlc discover --build-registry` |
| **Index for RAG** | Incremental (as code is written) | `pdlc index --repo <url>` |
| **Requirements** | `pdlc requirements --input <file>` | `pdlc requirements --input <file>` (same, but RAG-enhanced) |
| **Design** | `pdlc design --project <name>` | `pdlc design --story <id>` |
| **Create repos** | Auto-created in Phase 2 | Already exist |
| **Code generation** | `pdlc execute --story <id>` | `pdlc execute --story <id>` (same command, different behavior) |
| **Re-index after changes** | `pdlc reindex --repo <path>` | `pdlc reindex --repo <path>` |

---

# PART 4: BROWNFIELD-SPECIFIC GUARDRAILS

These guardrails apply **only** to brownfield projects and prevent the AI from introducing inconsistencies:

## 1. Pattern Enforcement

```yaml
# guardrails.yaml — per service
services:
  auth-service:
    enforce_patterns:
      architecture: "CQRS"
      di_container: "Microsoft.Extensions.DependencyInjection"
      orm: "EntityFrameworkCore"
      validation: "FluentValidation"
      testing: "xUnit + Moq"
    forbidden:
      - "Do NOT use Dapper (service uses EF Core)"
      - "Do NOT create static helper classes (use DI)"
      - "Do NOT use Console.WriteLine (use ILogger)"
    naming:
      controllers: "{Entity}Controller"
      services: "I{Name}Service / {Name}Service"
      repositories: "I{Entity}Repository / {Entity}Repository"
      commands: "{Action}{Entity}Command"
      queries: "Get{Entity}Query"
```

## 2. Regression Gate

```
Before any code change:
  1. Run: dotnet test → capture baseline (all pass? how many?)
  2. Apply AI-generated changes
  3. Run: dotnet test → compare with baseline
  4. If any EXISTING test fails:
     → STOP. Do not auto-fix existing tests.
     → Flag to developer: "Existing test X broke. Likely cause: Y"
  5. If only NEW tests fail:
     → AI can attempt fix (max 3 iterations)
```

## 3. Change Scope Limits

```yaml
# Prevent AI from making sweeping changes
change_limits:
  max_files_per_pr: 15
  max_lines_changed_per_file: 200
  max_new_dependencies: 3
  require_migration_review: true
  forbid_dropping_columns: true
  forbid_removing_endpoints: true
```

---

# PART 5: WHEN TO USE WHICH

## Use Greenfield When:
- Building a completely new product / service
- Rewriting a legacy system from scratch (with new repo)
- Creating a new microservice that doesn't exist yet
- PoC / prototype that may become production

## Use Brownfield When:
- Adding features to an existing system
- Maintaining / extending existing microservices
- Bug fixes and improvements
- Refactoring existing code
- Most enterprise work (90%+ of real-world scenarios)

## Hybrid Scenario: New Service in Existing Ecosystem

Sometimes you need to **add a new microservice** to an existing ecosystem. This is a hybrid:

```bash
# Phase 0: Discover existing services (brownfield)
pdlc discover --repos <existing-service-urls>

# Phase 2: Design the new service (greenfield for this service)
# BUT with awareness of existing services (brownfield context)
pdlc design --story 4521 --new-service "payment-service"

# The design agent:
# - Creates the new service as greenfield (new repo, new scaffold)
# - But respects existing ecosystem patterns
# - Generates API contracts compatible with existing services
# - Updates service registry with the new service
```

---

# PART 6: TOKEN USAGE — GREENFIELD vs BROWNFIELD

| Phase | Greenfield Tokens | Brownfield Tokens | Why Different |
|-------|------------------|-------------------|---------------|
| Phase 0 | 0 | HIGH (one-time) | Scanning + documenting existing code |
| Phase 1 | LOW | MEDIUM | Brownfield needs RAG over existing docs |
| Phase 2 | MEDIUM | MEDIUM | Similar effort, brownfield has more constraints |
| Phase 3 | LOW | HIGHER | Brownfield sends existing code patterns as context |
| RAG index | Small (grows over time) | Large (existing codebase) | More code to index |

### Token Optimization per Project Type

**Greenfield:**
- Keep context small — there isn't much code yet
- Use local models for boilerplate (scaffolding, config files)
- Cloud models only for architecture decisions and complex logic

**Brownfield:**
- RAG is critical — never send full files, only relevant chunks
- Index once, query many times
- Use SpecLoom's approach: ~370 tokens per task, not thousands
- Pattern docs are high-value, low-token (send conventions, not full codebase)
- Incremental re-indexing after each PR merge (don't re-index everything)
