# AI-PDLC Flow — Planning Document

## Overview

An AI-augmented Product Development Life Cycle across 5 phases, with initial focus on **Phases 1–3**. The system uses Azure DevOps (Boards + Wiki) as the source of truth, VS Code + GitHub Copilot for development, and a spec-driven (not vibe-coding) approach for AI code generation.

---

## Phase Outputs Summary

| Phase | Key Inputs | AI-Generated Outputs | Stored In |
|-------|-----------|----------------------|-----------|
| 1. Requirements Gathering | Stakeholder input, raw requirements | BRD, FRD, User Stories, Acceptance Criteria | Azure DevOps Wiki + Boards |
| 2. Design & Architecture | BRD, FRD, User Stories | ARD, EDR, HLD, LLD, API Contracts, Data Models | Azure DevOps Wiki |
| 3. Coding | User Story + EDR + LLD | Spec Files → Code → Unit Tests → Code Docs | Azure DevOps Repos (per microservice) |
| 4. Testing | Code + Acceptance Criteria | Test Plans, Integration Tests, Reports | Azure DevOps Test Plans |
| 5. Deployment | Tested Code + Config | Release Notes, Deployment Manifests, Runbooks | Azure DevOps Pipelines |

---

## Phase 1 — Requirements Gathering

### Inputs
- Stakeholder conversations, emails, meeting notes (pasted or uploaded)
- Existing documentation / legacy system context

### AI-Generated Outputs

| Document | Description |
|----------|-------------|
| **BRD** (Business Requirements Document) | Business goals, scope, constraints, success metrics |
| **FRD** (Functional Requirements Document) | Functional specs, use cases, business rules |
| **User Stories** | Epics → Features → User Stories with acceptance criteria |
| **NFR Document** | Non-functional requirements (perf, security, scalability) |
| **Glossary** | Domain terms and definitions |

### Workflow
```
Stakeholder Input
    ↓
AI Agent (LLM + RAG over existing docs)
    ↓
Draft BRD + FRD → Human Review → Finalize
    ↓
Auto-create User Stories in Azure DevOps Boards
    ↓
Link BRD/FRD pages to Azure DevOps Wiki
```

### Tools & Integrations
- **Azure DevOps REST API** — create/update Wiki pages, create Work Items (User Stories)
- **LlamaIndex** — RAG over existing docs to reduce token usage (only send relevant context)
- **Ollama / local LLM** — for summarization and drafting (reduces cloud LLM token cost)

---

## Phase 2 — Design & Architecture

### Inputs
- BRD, FRD, User Stories from Phase 1
- Existing codebase context (repo structure, existing APIs, schemas)

### AI-Generated Outputs

| Document | Description |
|----------|-------------|
| **ARD** (Architecture Requirements Document) | System architecture, tech stack decisions, constraints |
| **EDR** (Engineering Design Record) | Detailed design decisions, trade-offs, alternatives considered |
| **HLD** (High-Level Design) | Component diagrams, service boundaries, data flow |
| **LLD** (Low-Level Design) | Class diagrams, sequence diagrams, DB schemas, API contracts |
| **API Contract Specs** | OpenAPI/Swagger specs per microservice |
| **Data Model Specs** | Entity schemas, migration scripts structure |

### Workflow
```
BRD + FRD + User Stories
    ↓
AI Agent (RAG over existing codebase + docs)
    ↓
Draft ARD + EDR + HLD → Architect Review → Finalize
    ↓
Generate LLD + API Contracts → Dev Lead Review → Finalize
    ↓
Publish all to Azure DevOps Wiki (linked to User Stories)
```

### Tools & Integrations
- **LlamaIndex** — index existing repos for codebase-aware design
- **Azure DevOps REST API** — Wiki CRUD, link work items to wiki pages
- **Mermaid / PlantUML** — AI generates diagram-as-code (rendered in Wiki)

---

## Phase 3 — Coding (Spec-Driven)

### Why Spec-Driven, Not Vibe Coding
Vibe coding = "just prompt and hope." Spec-driven = structured, reviewable, deterministic:

1. **Spec file generated first** (what to build, file-by-file)
2. **Human reviews the spec** (catches hallucinations before code exists)
3. **Code generated from approved spec** (bounded, predictable)
4. **Tests generated alongside code** (spec defines expected behavior)

### Inputs
- User Story (from Azure DevOps Board)
- EDR + LLD + API Contracts (from Phase 2)
- Existing codebase context (from the target microservice repo)

### AI-Generated Outputs

| Output | Description |
|--------|-------------|
| **Spec File** | JSON/YAML describing: files to create/modify, functions, interfaces, dependencies |
| **Source Code** | Implementation generated from spec, respecting existing patterns |
| **Unit Tests** | Tests generated from acceptance criteria + spec |
| **Code Documentation** | Inline docs + API docs (auto-generated, not comments-as-docs) |
| **Changelog Entry** | Auto-generated from diff |

### Workflow
```
User Story (Azure DevOps)
    ↓
Fetch linked EDR + LLD + API Contracts
    ↓
AI generates Spec File (files to create, functions, interfaces)
    ↓
Developer reviews Spec → Approve / Modify
    ↓
AI generates Code + Tests from approved Spec
    ↓
Guardrails check (lint, arch rules, security patterns)
    ↓
Push to microservice repo (Azure DevOps)
    ↓
SonarQube scan + BlackDuck scan
    ↓
Findings fed back to AI → Auto-fix → Re-scan (loop)
    ↓
PR created → Human Code Review → Merge
```

### Multi-Repo Microservice Handling
Each microservice lives in its own Azure DevOps repo. The system must:
1. **Identify target repo(s)** from the User Story (tags, area path, or AI inference)
2. **Clone/pull only the affected repo** (not all repos)
3. **Index only that repo's codebase** via LlamaIndex (token efficiency)
4. **Generate code in the correct repo context** (namespaces, patterns, deps)
5. **Create PR in the correct repo**

---

## Guardrails

| Layer | Guardrail | Tool |
|-------|-----------|------|
| **Prompt** | System prompts enforce coding standards, forbidden patterns | Custom prompt templates |
| **Spec** | Schema validation on spec files before code gen | JSON Schema / Pydantic |
| **Code** | Linting, formatting | ESLint / Prettier / Ruff |
| **Architecture** | Import rules, layer violations, dependency direction | ArchUnit / custom rules |
| **Security** | Vulnerability scanning, license compliance | BlackDuck |
| **Quality** | Code smells, duplication, coverage | SonarQube |
| **Review** | AI-generated PR descriptions, mandatory human review | Azure DevOps PR policies |

### Feedback Loop (BlackDuck + SonarQube)
```
Code Generated
    ↓
SonarQube Scan → findings (bugs, smells, coverage gaps)
BlackDuck Scan → findings (vulnerabilities, license issues)
    ↓
Findings converted to structured prompt
    ↓
AI Agent fixes issues (with RAG context of the fix patterns)
    ↓
Re-scan → repeat until clean (max 3 iterations, then escalate to human)
```

---

## Token Optimization Strategy

### Problem
Sending full codebases + full documents to LLMs = massive token usage = high cost + slow.

### Solutions

| Strategy | How | Tool |
|----------|-----|------|
| **RAG (Retrieval-Augmented Generation)** | Index docs + code, retrieve only relevant chunks | **LlamaIndex** |
| **Local/smaller models for simple tasks** | Summarization, classification, boilerplate | **Ollama** (Llama 3, CodeLlama, Mistral) |
| **Tiered model routing** | Simple tasks → small model, complex tasks → GPT-4/Claude | Custom router |
| **Spec-driven approach** | Spec constrains context window; only relevant files sent | Spec files |
| **Codebase indexing** | Embed repo once, query incrementally | **LlamaIndex** + vector store |
| **Prompt caching** | Cache common system prompts, reuse across calls | LLM provider caching (Anthropic, OpenAI) |
| **Diff-based context** | For fixes, send only the diff + surrounding context, not full files | Custom chunking |
| **Document sectioning** | Split BRD/ARD into sections, retrieve only relevant ones | LlamaIndex with metadata filtering |

### Recommended Open Source Stack

| Component | Tool | Purpose |
|-----------|------|---------|
| RAG Framework | **LlamaIndex** | Document/code indexing, retrieval, query engine |
| Vector Store | **Qdrant** or **ChromaDB** | Store embeddings locally (no cloud cost) |
| Local LLM | **Ollama** | Run Llama 3 / CodeLlama / Mistral locally |
| Orchestration | **LangGraph** or **CrewAI** | Multi-agent workflows (phase coordination) |
| Code Generation | **Aider** or **Continue.dev** | Spec-driven code gen in VS Code |
| API Specs | **OpenAPI Generator** | Generate server stubs from API contracts |
| Diagrams | **Mermaid** | AI-generated architecture diagrams |
| Embeddings | **sentence-transformers** | Local embedding model (no API cost) |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     AI-PDLC Orchestrator                     │
│                  (Python / LangGraph / CrewAI)               │
├──────────┬──────────────┬──────────────┬────────────────────┤
│ Phase 1  │   Phase 2    │   Phase 3    │   Phase 4 & 5      │
│ Req Agent│ Design Agent │ Coding Agent │   (Future)         │
└────┬─────┴──────┬───────┴──────┬───────┴────────────────────┘
     │            │              │
     ▼            ▼              ▼
┌─────────┐ ┌──────────┐ ┌─────────────┐
│ LlamaIndex RAG Layer  │ │ Guardrails  │
│ (Doc + Code Indexing) │ │   Engine    │
└────┬────────┬─────────┘ └──────┬──────┘
     │        │                  │
     ▼        ▼                  ▼
┌────────┐ ┌────────┐    ┌────────────┐
│ Ollama │ │ Cloud  │    │ SonarQube  │
│ (Local)│ │  LLM   │    │ BlackDuck  │
└────────┘ └────────┘    └────────────┘
     │        │
     ▼        ▼
┌───────────────────────────────────────┐
│         Azure DevOps APIs             │
│  ┌───────┐ ┌──────┐ ┌──────────────┐ │
│  │ Boards│ │ Wiki │ │ Repos (Git)  │ │
│  └───────┘ └──────┘ └──────────────┘ │
└───────────────────────────────────────┘
```

---

## Implementation Roadmap

### Milestone 1 — Foundation (Weeks 1–2)
- [ ] Set up Python project with dependency management
- [ ] Azure DevOps API client (Boards, Wiki, Repos)
- [ ] LlamaIndex setup with local vector store (ChromaDB/Qdrant)
- [ ] Ollama setup with CodeLlama/Llama 3
- [ ] Basic prompt templates for each document type

### Milestone 2 — Phase 1 Agent (Weeks 3–4)
- [ ] Requirements ingestion pipeline
- [ ] BRD/FRD generation with RAG
- [ ] Auto-create User Stories in Azure DevOps
- [ ] Wiki page creation/update
- [ ] Human review workflow

### Milestone 3 — Phase 2 Agent (Weeks 5–6)
- [ ] Codebase indexing per microservice repo
- [ ] ARD/EDR/HLD/LLD generation
- [ ] API contract (OpenAPI) generation
- [ ] Diagram generation (Mermaid)
- [ ] Wiki publishing with work item linking

### Milestone 4 — Phase 3 Agent (Weeks 7–10)
- [ ] Spec file schema and generation
- [ ] Code generation from spec (multi-repo aware)
- [ ] Unit test generation
- [ ] Code documentation generation
- [ ] SonarQube + BlackDuck integration
- [ ] Feedback loop (scan → fix → re-scan)
- [ ] PR creation in Azure DevOps

### Milestone 5 — Guardrails & Optimization (Weeks 11–12)
- [ ] Tiered model routing (local vs cloud)
- [ ] Token usage monitoring and alerting
- [ ] Prompt caching implementation
- [ ] Architecture enforcement rules
- [ ] End-to-end testing of full flow

---

## Decisions Made

1. **LLM** — Ollama (local, free) with Llama 3 8B (reasoning) + DeepSeek Coder V2 16B (code). Cloud LLM optional for complex tasks.
2. **Spec-driven tool** — OpenSpec (lightweight, multi-repo aware, open source)
3. **Code generation** — Aider (open source, git-aware, scriptable, works with any LLM)
4. **RAG** — LlamaIndex + ChromaDB (all local, zero cloud cost)
5. **Vector store** — ChromaDB (simple, embedded, sufficient for dev teams)
6. **CLI framework** — Python + Click + Rich (custom `pdlc` CLI)
7. **Azure DevOps integration** — `azure-devops` Python SDK
8. **Three modes** — Microservices + Orch Repo / Microservices without Orch / Standalone
9. **PR policy** — Always human review. Never auto-merge.

## Related Documents

- [Implementation Guide: Greenfield vs Brownfield](./AI-PDLC-IMPLEMENTATION-GUIDE.md)
- [Setup Guide: Step-by-Step Installation & Commands](./AI-PDLC-SETUP-GUIDE.md)
