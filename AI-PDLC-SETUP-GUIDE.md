# AI-PDLC — Step-by-Step Setup & Implementation Guide

## Three Modes of Operation

| Mode | When to Use | Orchestration Repo? |
|------|-------------|-------------------|
| **Mode A: Microservices + Orchestration Repo** | Multiple services, team has a central orch repo | Yes |
| **Mode B: Microservices, No Orchestration Repo** | Multiple services, no central repo (AI creates one) | Created automatically |
| **Mode C: Single Independent Project** | Standalone app, monolith, or single service | No (runs in-project) |

All three modes use the **same CLI tool (`pdlc`)** — it adapts based on context.

---

# PREREQUISITES — Install Once (All Modes)

## Step 1: System Requirements

```bash
# macOS
brew install python@3.12 git node

# Windows
winget install Python.Python.3.12
winget install Git.Git
winget install OpenJS.NodeJS.LTS

# Linux (Ubuntu/Debian)
sudo apt update && sudo apt install -y python3.12 python3.12-venv python3-pip git nodejs npm
```

## Step 2: Install Ollama (Local LLM — Zero API Cost)

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows — download from https://ollama.com/download

# Pull required models
ollama pull llama3:8b              # General reasoning (fast, 4.7GB)
ollama pull deepseek-coder-v2:16b  # Code generation (best open source, 9.1GB)
ollama pull nomic-embed-text       # Embeddings (for RAG, 274MB)
```

Verify:
```bash
ollama list
# Should show llama3:8b, deepseek-coder-v2:16b, nomic-embed-text
```

## Step 3: Install Aider (AI Code Generation — Open Source)

```bash
# Aider is the best open-source spec-to-code tool
# Git-aware, diff-based edits, works with any LLM
pip install aider-chat
```

Verify:
```bash
aider --version
```

## Step 4: Install OpenSpec (Spec-Driven Development — Open Source)

```bash
# OpenSpec — lightweight, multi-repo aware, spec-before-code
pip install openspec
```

## Step 5: Install Azure DevOps CLI + Python SDK

```bash
# Azure CLI + DevOps extension
# macOS
brew install azure-cli
az extension add --name azure-devops

# Windows
winget install Microsoft.AzureCLI
az extension add --name azure-devops

# Python SDK for programmatic access
pip install azure-devops msrest
```

Configure Azure DevOps:
```bash
# Login
az login

# Set defaults
az devops configure --defaults organization=https://dev.azure.com/YOUR_ORG project=YOUR_PROJECT

# Create a PAT (Personal Access Token) in Azure DevOps portal:
# https://dev.azure.com/YOUR_ORG/_usersettings/tokens
# Scopes needed: Work Items (Read/Write), Code (Read/Write), Wiki (Read/Write)
# Save the PAT — you'll need it in Step 7
```

## Step 6: Install LlamaIndex + Vector Store (RAG — Token Optimization)

```bash
pip install llama-index llama-index-llms-ollama llama-index-embeddings-huggingface chromadb
```

## Step 7: Install the PDLC CLI Tool

```bash
# Install uv (fast Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create and install the pdlc tool
pip install pdlc-ai   # (our custom package — we will build this)
```

> **Note:** `pdlc-ai` is the package we will build. For now, we set up the orchestration repo manually. See the implementation section below.

## Step 8: Configure Environment

Create a `.env` file (or set environment variables):

```bash
# Azure DevOps
export AZURE_DEVOPS_ORG="https://dev.azure.com/YOUR_ORG"
export AZURE_DEVOPS_PROJECT="YOUR_PROJECT"
export AZURE_DEVOPS_PAT="your-personal-access-token"

# LLM Configuration
export OLLAMA_HOST="http://localhost:11434"
export PDLC_CODE_MODEL="deepseek-coder-v2:16b"
export PDLC_REASONING_MODEL="llama3:8b"
export PDLC_EMBED_MODEL="nomic-embed-text"

# Optional: Cloud LLM for complex tasks (only if local isn't good enough)
# export OPENAI_API_KEY="sk-..."
# export AZURE_OPENAI_API_KEY="..."
# export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
```

## Step 9: Install VS Code CLI (if not already available)

```bash
# Verify VS Code CLI works
code --version

# If not found, open VS Code → Command Palette → "Shell Command: Install 'code' command in PATH"
```

---

# FIRST-TIME SETUP — By Mode

---

## MODE A: Microservices + Existing Orchestration Repo

**Scenario:** You already have an orchestration repo. Services are in separate Azure DevOps repos.

### A1. Clone and Set Up the Orchestration Repo

```bash
# Clone your existing orchestration repo
git clone https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/orchestration-repo
cd orchestration-repo

# Initialize PDLC in the orchestration repo
pdlc init --mode microservices
```

This creates:

```
orchestration-repo/
├── .pdlc/
│   ├── config.yaml              # Main configuration
│   ├── service-registry.yaml    # All microservices (you fill this or auto-discover)
│   ├── guardrails.yaml          # Coding standards per service
│   └── templates/               # Document templates (BRD, ARD, EDR, etc.)
├── .openspec/                   # OpenSpec spec-driven workflow files
│   ├── constitution.md
│   └── changes/
└── (your existing orch repo code)
```

### A2. Register Your Microservices

**Option 1: Manual registration**

```bash
pdlc service add --name "auth-service" \
  --repo "https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/auth-service" \
  --tech "dotnet-8" \
  --description "Authentication and authorization"

pdlc service add --name "user-service" \
  --repo "https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/user-service" \
  --tech "dotnet-8" \
  --description "User profile management"

pdlc service add --name "notification-service" \
  --repo "https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/notification-service" \
  --tech "node-20" \
  --description "Email and push notifications"
```

**Option 2: Auto-discover from Azure DevOps**

```bash
# Scans all repos in the Azure DevOps project, analyzes each
pdlc discover --auto
```

This clones each repo temporarily, analyzes the tech stack, APIs, patterns, and populates the service registry automatically.

### A3. Index Existing Codebases (for RAG)

```bash
# Index all registered services (one-time, takes a few minutes per repo)
pdlc index --all

# Or index one at a time
pdlc index --service auth-service
pdlc index --service user-service
```

This creates a ChromaDB vector store with embeddings of all your code and docs. Future queries only retrieve relevant chunks (token-efficient).

### A4. Verify Setup

```bash
pdlc status
```

Expected output:
```
PDLC Configuration
  Mode:              microservices
  Azure DevOps:      ✓ Connected (org: YOUR_ORG, project: YOUR_PROJECT)
  Ollama:            ✓ Running (models: llama3:8b, deepseek-coder-v2:16b, nomic-embed-text)
  RAG Index:         ✓ 3 services indexed (auth-service, user-service, notification-service)
  OpenSpec:          ✓ Initialized
  Aider:             ✓ Available

Registered Services:
  auth-service           dotnet-8       ✓ indexed    3 endpoints
  user-service           dotnet-8       ✓ indexed    5 endpoints
  notification-service   node-20        ✓ indexed    2 endpoints
```

---

## MODE B: Microservices, No Orchestration Repo

**Scenario:** You have microservices in separate repos but no central orchestration repo.

### B1. Create the Orchestration Repo

```bash
# Create a new directory
mkdir pdlc-orchestrator && cd pdlc-orchestrator
git init

# Initialize PDLC — it scaffolds everything
pdlc init --mode microservices --create-repo

# This also creates the repo in Azure DevOps
pdlc repo create --name "pdlc-orchestrator" --push
```

### B2. Continue with Steps A2, A3, A4

Same as Mode A from step A2 onwards.

---

## MODE C: Single Independent Project

**Scenario:** Standalone app, single repo, no microservices.

### C1. Set Up in Your Project Repo

```bash
# Go to your project
cd /path/to/your/project

# Initialize PDLC in single-project mode
pdlc init --mode standalone
```

This creates:
```
your-project/
├── .pdlc/
│   ├── config.yaml
│   ├── guardrails.yaml
│   └── templates/
├── .openspec/
│   ├── constitution.md
│   └── changes/
└── (your existing project code)
```

### C2. Index the Codebase

```bash
pdlc index
```

### C3. Verify

```bash
pdlc status
```

---

# DAILY USAGE — The Developer Workflow

---

## FLOW 1: Full Flow (User Story → Code)

### For Microservices (Mode A / B)

**Step 1: Developer provides a user story**

```bash
cd orchestration-repo

# Option A: Pass the Azure DevOps work item ID
pdlc run --story 4521

# Option B: Pass a description (PDLC creates the story in Azure DevOps)
pdlc run --describe "As a user, I want to reset my password via email so I can regain access to my account"
```

**Step 2: AI analyzes and identifies affected services**

```
🔍 Analyzing story #4521: "As a user, I want to reset my password via email"

📋 Reading linked documents...
   ├── BRD: Product Requirements v2.1 (from Wiki)
   ├── ARD: System Architecture (from Wiki)
   └── EDR: Authentication Design (from Wiki)

🔎 Identifying affected services...

┌──────────────────────────────────────────────────────────────┐
│ AFFECTED SERVICES                                            │
│                                                              │
│ 1. auth-service (PRIMARY)                                    │
│    Changes: New password reset endpoints                     │
│    • POST /api/auth/password-reset-request                  │
│    • POST /api/auth/password-reset                          │
│    • New: PasswordResetService, PasswordResetToken entity   │
│    Estimated files: 6 new, 2 modified                       │
│                                                              │
│ 2. notification-service (SECONDARY)                          │
│    Changes: New email template for password reset            │
│    • New template: password-reset                           │
│    • Modify: TemplateRegistry                               │
│    Estimated files: 2 new, 1 modified                       │
│                                                              │
│ 3. api-gateway (MINOR)                                       │
│    Changes: Add route for new endpoints                      │
│    Estimated files: 0 new, 1 modified                       │
└──────────────────────────────────────────────────────────────┘

📝 Creating sub-tasks in Azure DevOps...
   ├── Task #4522: [auth-service] Implement password reset flow
   ├── Task #4523: [notification-service] Add password reset email template
   └── Task #4524: [api-gateway] Route password reset endpoints

▶ Proceed with code generation? [Y/n]:
```

**Step 3: Developer confirms → AI opens repos and generates code**

```
▶ Proceed with code generation? [Y/n]: y

▶ Generate for all services or pick? [A]ll / [P]ick: a

═══════════════════════════════════════════════════════
Processing: auth-service (Task #4522)
═══════════════════════════════════════════════════════

📦 Cloning auth-service...
   Branch: feature/story-4521-password-reset

📊 Indexing current codebase... done (using RAG, 847 tokens)

📝 Generating spec...

┌─ SPEC: auth-service ────────────────────────────────────┐
│                                                          │
│ Files to CREATE:                                         │
│   src/Commands/RequestPasswordResetCommand.cs            │
│   src/Commands/ResetPasswordCommand.cs                   │
│   src/Services/IPasswordResetService.cs                  │
│   src/Services/PasswordResetService.cs                   │
│   src/Entities/PasswordResetToken.cs                     │
│   tests/PasswordResetServiceTests.cs                     │
│                                                          │
│ Files to MODIFY:                                         │
│   src/Controllers/AuthController.cs (+2 endpoints)       │
│   src/DI/ServiceRegistration.cs (+1 registration)       │
│                                                          │
│ Patterns followed:                                       │
│   ✓ CQRS (matching existing commands)                   │
│   ✓ MediatR (matching existing handlers)                │
│   ✓ FluentValidation (matching existing validators)     │
│   ✓ Repository pattern (matching existing data access)  │
│                                                          │
└──────────────────────────────────────────────────────────┘

▶ Approve spec? [Y]es / [E]dit / [S]kip: y

🔨 Generating code from spec...
   ├── src/Commands/RequestPasswordResetCommand.cs    ✓
   ├── src/Commands/ResetPasswordCommand.cs           ✓
   ├── src/Services/IPasswordResetService.cs          ✓
   ├── src/Services/PasswordResetService.cs           ✓
   ├── src/Entities/PasswordResetToken.cs             ✓
   ├── tests/PasswordResetServiceTests.cs             ✓
   ├── src/Controllers/AuthController.cs (modified)   ✓
   └── src/DI/ServiceRegistration.cs (modified)       ✓

🧪 Running existing tests... 42 passed, 0 failed ✓
🧪 Running new tests... 8 passed, 0 failed ✓

🔍 Running SonarQube scan...
   └── 1 issue: Code smell in PasswordResetService.cs (cognitive complexity)
   └── Auto-fixing... ✓
   └── Re-scan... clean ✓

🔍 Running BlackDuck scan...
   └── No new vulnerabilities ✓

💻 Opening in VS Code...
   (VS Code opens with auth-service, generated files visible)

📋 Creating PR in Azure DevOps...
   └── PR #87: "feat: implement password reset flow (Story #4521)"
   └── URL: https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/auth-service/pullrequest/87

✅ auth-service complete!

═══════════════════════════════════════════════════════
Processing: notification-service (Task #4523)
═══════════════════════════════════════════════════════
(same flow repeats)

═══════════════════════════════════════════════════════
Processing: api-gateway (Task #4524)
═══════════════════════════════════════════════════════
(same flow repeats)

═══════════════════════════════════════════════════════
✅ ALL DONE
═══════════════════════════════════════════════════════
Summary:
  Story #4521: 3 services updated
  PRs created: #87 (auth), #88 (notification), #89 (gateway)
  Sub-tasks updated: #4522 ✓, #4523 ✓, #4524 ✓
  SonarQube: All clean
  BlackDuck: No vulnerabilities
  VS Code: 3 windows open for review
```

---

### For Single Project (Mode C)

```bash
cd /path/to/your/project

# Option A: With Azure DevOps story ID
pdlc run --story 4521

# Option B: With description
pdlc run --describe "Add password reset feature with email verification"
```

The flow is simpler — no service identification needed:

```
🔍 Analyzing story #4521: "Add password reset feature"

📊 Indexing codebase... done

📝 Generating spec...
   (spec shown, developer approves)

🔨 Generating code...
   (code generated)

🧪 Running tests... passed ✓
🔍 Running scans... clean ✓

📋 Creating PR...
   └── PR #45: "feat: add password reset feature (Story #4521)"

✅ Done!
```

---

## FLOW 2: Requirements Only (Phase 1)

```bash
# Generate BRD + FRD + User Stories from raw input
pdlc requirements --input requirements.md

# Interactive mode — AI asks clarifying questions
pdlc requirements --interactive

# From meeting transcript
pdlc requirements --transcript meeting-notes.txt
```

## FLOW 3: Design Only (Phase 2)

```bash
# Generate ARD + EDR + HLD + LLD for a set of user stories
pdlc design --epic 4500

# For a single story
pdlc design --story 4521
```

## FLOW 4: Discover & Document (Brownfield Phase 0)

```bash
# Auto-discover and document all repos
pdlc discover --auto

# Discover a specific service
pdlc discover --repo https://dev.azure.com/YOUR_ORG/YOUR_PROJECT/_git/auth-service

# Re-index after changes
pdlc reindex --service auth-service
```

---

# IMPLEMENTATION — Building the `pdlc` CLI

---

## Project Structure

```
pdlc-cli/
├── pyproject.toml
├── README.md
├── src/
│   └── pdlc/
│       ├── __init__.py
│       ├── cli.py                    # Click CLI entry point
│       ├── config.py                 # Configuration management
│       │
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── analyzer.py           # Story analysis, service identification
│       │   ├── requirements.py       # BRD/FRD generation
│       │   ├── designer.py           # ARD/EDR/HLD/LLD generation
│       │   ├── coder.py              # Spec + code generation (wraps Aider)
│       │   └── reviewer.py           # SonarQube/BlackDuck feedback loop
│       │
│       ├── integrations/
│       │   ├── __init__.py
│       │   ├── azure_devops.py       # Boards, Wiki, Repos API
│       │   ├── ollama_client.py      # Local LLM calls
│       │   ├── sonarqube.py          # Scan trigger + findings
│       │   ├── blackduck.py          # Scan trigger + findings
│       │   └── vscode.py             # Open repos/files in VS Code
│       │
│       ├── rag/
│       │   ├── __init__.py
│       │   ├── indexer.py            # LlamaIndex code/doc indexing
│       │   ├── retriever.py          # Query relevant context
│       │   └── store.py              # ChromaDB wrapper
│       │
│       ├── spec/
│       │   ├── __init__.py
│       │   ├── generator.py          # Generate spec files
│       │   ├── validator.py          # Validate spec against schema
│       │   └── schema.py             # Spec file JSON schema
│       │
│       └── templates/
│           ├── brd.md
│           ├── frd.md
│           ├── ard.md
│           ├── edr.md
│           ├── hld.md
│           ├── lld.md
│           └── prompts/
│               ├── analyze_story.txt
│               ├── generate_spec.txt
│               ├── generate_code.txt
│               └── fix_findings.txt
│
├── tests/
│   ├── test_analyzer.py
│   ├── test_azure_devops.py
│   └── test_coder.py
│
└── requirements.txt
```

## Key Dependencies (requirements.txt)

```
# CLI
click>=8.1
rich>=13.0                  # Beautiful terminal output

# LLM & RAG
llama-index>=0.11
llama-index-llms-ollama
llama-index-embeddings-huggingface
chromadb>=0.5

# Code Generation
aider-chat>=0.50

# Azure DevOps
azure-devops>=7.1
msrest>=0.7

# OpenSpec
openspec>=1.0

# Utilities
pydantic>=2.0              # Config and spec validation
pyyaml>=6.0
python-dotenv>=1.0
gitpython>=3.1             # Git operations
httpx>=0.27                # HTTP client for API calls
```

## Core Implementation Files

### cli.py — Main Entry Point

```python
import click
from rich.console import Console

console = Console()

@click.group()
@click.pass_context
def cli(ctx):
    """AI-PDLC: Spec-driven development lifecycle automation."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config()

@cli.command()
@click.option("--mode", type=click.Choice(["microservices", "standalone"]), required=True)
@click.option("--create-repo", is_flag=True, help="Create orchestration repo in Azure DevOps")
def init(mode, create_repo):
    """Initialize PDLC in the current directory."""
    # Scaffold .pdlc/ directory, config files, templates
    # If microservices mode, create service-registry.yaml
    # Initialize OpenSpec
    ...

@cli.command()
@click.option("--story", type=int, help="Azure DevOps work item ID")
@click.option("--describe", type=str, help="Natural language description")
@click.option("--interactive", is_flag=True, help="Pause for approval at each step")
def run(story, describe, interactive):
    """Main command: Analyze story → identify services → generate code."""
    config = load_config()

    # 1. Get or create the user story
    if describe:
        story_id = create_story_in_azure_devops(describe)
    else:
        story_id = story

    # 2. Fetch story details
    story_data = fetch_story(story_id)

    # 3. Fetch linked design docs via RAG
    context = retrieve_design_context(story_data)

    # 4. Identify affected services
    if config["mode"] == "microservices":
        affected = analyze_affected_services(story_data, context)
        display_affected_services(affected)
        create_subtasks(story_id, affected)

        if interactive or click.confirm("Proceed with code generation?"):
            for service in affected:
                process_service(service, story_data, context)
    else:
        # Standalone mode — process current project
        process_standalone(story_data, context)

@cli.command()
@click.option("--auto", is_flag=True)
@click.option("--repo", type=str)
def discover(auto, repo):
    """Discover and document existing codebases (brownfield)."""
    ...

@cli.command()
@click.option("--name", required=True)
@click.option("--repo", required=True)
@click.option("--tech", required=True)
@click.option("--description", required=True)
def service_add(name, repo, tech, description):
    """Register a microservice."""
    ...

@cli.command()
@click.option("--all", "index_all", is_flag=True)
@click.option("--service", type=str)
def index(index_all, service):
    """Index codebases for RAG."""
    ...

@cli.command()
def status():
    """Show current PDLC configuration and status."""
    ...

def process_service(service, story_data, context):
    """Full flow for one microservice."""
    repo_path = clone_or_pull(service["repo"])
    branch = create_branch(repo_path, story_data["id"])

    # Index this repo's code
    repo_context = index_repo(repo_path)

    # Generate spec
    spec = generate_spec(story_data, context, repo_context, service)
    display_spec(spec)

    if click.confirm("Approve spec?"):
        # Generate code using Aider
        generated_files = generate_code(repo_path, spec)

        # Run existing tests
        run_tests(repo_path, phase="pre-change")

        # Run scans
        scan_and_fix_loop(repo_path, max_iterations=3)

        # Open in VS Code
        open_in_vscode(repo_path, generated_files)

        # Create PR
        create_pr(repo_path, story_data, service)

if __name__ == "__main__":
    cli()
```

### analyzer.py — Story Analysis & Service Identification

```python
from llama_index.llms.ollama import Ollama
from pdlc.rag.retriever import retrieve_context

def analyze_affected_services(story_data, design_context):
    """Identify which microservices are affected by a user story."""

    llm = Ollama(model="llama3:8b", request_timeout=120)
    service_registry = load_service_registry()

    prompt = f"""You are analyzing a user story to identify which microservices need changes.

SERVICE REGISTRY:
{format_registry(service_registry)}

USER STORY:
Title: {story_data['title']}
Description: {story_data['description']}
Acceptance Criteria: {story_data['acceptance_criteria']}

DESIGN CONTEXT:
{design_context}

For each affected service, provide:
1. Service name
2. Type of change (PRIMARY / SECONDARY / MINOR)
3. What changes are needed (new endpoints, modified logic, etc.)
4. Estimated files to create and modify

Return as structured JSON."""

    response = llm.complete(prompt)
    return parse_affected_services(response.text)
```

### coder.py — Code Generation (Wraps Aider)

```python
import subprocess
from pathlib import Path

def generate_code(repo_path, spec):
    """Generate code from an approved spec using Aider."""

    # Build the Aider prompt from the spec
    aider_prompt = build_aider_prompt(spec)

    # Run Aider in non-interactive mode with local model
    result = subprocess.run(
        [
            "aider",
            "--model", f"ollama/{PDLC_CODE_MODEL}",
            "--no-auto-commits",        # We handle commits ourselves
            "--yes-always",             # Non-interactive
            "--message", aider_prompt,
            *get_target_files(spec),    # Only pass relevant files
        ],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )

    return get_changed_files(repo_path)


def build_aider_prompt(spec):
    """Convert a spec into an Aider-compatible prompt."""

    prompt_parts = []

    for item in spec["changes"]:
        if item["action"] == "create":
            prompt_parts.append(
                f"Create file `{item['file']}` with the following:\n"
                f"- Purpose: {item['purpose']}\n"
                f"- Implements: {item['interface']}\n"
                f"- Pattern: Follow the same pattern as {item['reference_file']}\n"
            )
        elif item["action"] == "modify":
            prompt_parts.append(
                f"Modify file `{item['file']}`:\n"
                f"- Changes: {item['description']}\n"
            )

    prompt_parts.append(
        f"\nCoding standards:\n{spec['guardrails']}\n"
        f"\nExisting patterns to follow:\n{spec['patterns']}\n"
    )

    return "\n".join(prompt_parts)
```

### vscode.py — VS Code Integration

```python
import subprocess

def open_in_vscode(repo_path, files=None):
    """Open a repo in VS Code, optionally with specific files."""

    # Open repo in a new VS Code window
    subprocess.run(["code", "--new-window", str(repo_path)])

    # Open specific generated/modified files
    if files:
        for f in files:
            file_path = Path(repo_path) / f
            subprocess.run(["code", "--goto", f"{file_path}:1"])
```

### azure_devops.py — Boards + Wiki + Repos

```python
from azure.devops.connection import Connection
from msrest.authentication import BasicAuthentication

class AzureDevOpsClient:
    def __init__(self, org_url, pat, project):
        credentials = BasicAuthentication("", pat)
        connection = Connection(base_url=org_url, creds=credentials)
        self.wit_client = connection.clients.get_work_item_tracking_client()
        self.git_client = connection.clients.get_git_client()
        self.wiki_client = connection.clients.get_wiki_client()
        self.project = project

    def get_story(self, story_id):
        """Fetch a user story from Azure DevOps Boards."""
        work_item = self.wit_client.get_work_item(story_id, expand="All")
        return {
            "id": work_item.id,
            "title": work_item.fields["System.Title"],
            "description": work_item.fields.get("System.Description", ""),
            "acceptance_criteria": work_item.fields.get("Microsoft.VSTS.Common.AcceptanceCriteria", ""),
            "state": work_item.fields["System.State"],
        }

    def create_subtask(self, parent_id, title, description):
        """Create a sub-task linked to a parent story."""
        document = [
            {"op": "add", "path": "/fields/System.Title", "value": title},
            {"op": "add", "path": "/fields/System.Description", "value": description},
            {"op": "add", "path": "/fields/System.WorkItemType", "value": "Task"},
            {
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "System.LinkTypes.Hierarchy-Reverse",
                    "url": f"{self.org_url}/{self.project}/_apis/wit/workItems/{parent_id}",
                },
            },
        ]
        return self.wit_client.create_work_item(document, self.project, "Task")

    def update_wiki_page(self, wiki_name, page_path, content):
        """Create or update a Wiki page."""
        ...

    def create_pull_request(self, repo_name, source_branch, target_branch, title, description):
        """Create a PR in Azure DevOps."""
        ...
```

---

# FIRST RUN — Step by Step

---

## Scenario: Brownfield Microservices (Most Common)

### Run 1: Discovery (One-Time)

```bash
cd orchestration-repo

# 1. Initialize
pdlc init --mode microservices

# 2. Register services (or auto-discover)
pdlc discover --auto

# 3. Review generated service registry
cat .pdlc/service-registry.yaml

# 4. Review generated documentation
# (auto-published to Azure DevOps Wiki)

# 5. Index all services for RAG
pdlc index --all

# 6. Verify everything
pdlc status
```

### Run 2: First User Story (Pilot)

Pick a **low-risk, simple story** for the first run:

```bash
# Run the full flow
pdlc run --story 4521 --interactive

# --interactive means it pauses at every step:
# 1. Shows affected services → you confirm
# 2. Shows spec per service → you approve
# 3. Shows generated code → you review
# 4. Shows scan results → you confirm PR creation
```

### Run 3: Production Use

Once you're comfortable:

```bash
# Full auto (still creates PR for human review, never auto-merges)
pdlc run --story 4525

# Or pick specific services
pdlc run --story 4525 --services auth-service,user-service
```

---

## Scenario: Greenfield New Project

```bash
# 1. Create orchestration repo
mkdir my-new-project && cd my-new-project
git init
pdlc init --mode microservices --create-repo

# 2. Generate requirements from stakeholder input
pdlc requirements --input stakeholder-notes.md
# → BRD, FRD created in Azure DevOps Wiki
# → User Stories created in Azure DevOps Boards

# 3. Generate design
pdlc design --epic 4500
# → ARD, EDR, HLD, LLD created
# → Service registry populated
# → Empty repos created and scaffolded in Azure DevOps

# 4. Start coding (sprint by sprint)
pdlc run --story 4521
```

---

## Scenario: Single Independent Project

```bash
# 1. Go to your project
cd /path/to/my-project

# 2. Initialize
pdlc init --mode standalone

# 3. Index existing code (brownfield) or skip (greenfield)
pdlc index

# 4. Run
pdlc run --story 4521
# No service identification — works directly in this repo
```

---

# TOOL SUMMARY

| Tool | Purpose | Install Command | Open Source | License |
|------|---------|----------------|-------------|---------|
| **Python 3.12** | Runtime | `brew install python@3.12` | Yes | PSF |
| **Ollama** | Local LLM runner | `curl -fsSL https://ollama.com/install.sh \| sh` | Yes | MIT |
| **Llama 3 8B** | Reasoning model | `ollama pull llama3:8b` | Yes | Meta |
| **DeepSeek Coder V2** | Code generation | `ollama pull deepseek-coder-v2:16b` | Yes | MIT |
| **Aider** | AI code editing | `pip install aider-chat` | Yes | Apache 2.0 |
| **OpenSpec** | Spec-driven workflow | `pip install openspec` | Yes | Open Source |
| **LlamaIndex** | RAG framework | `pip install llama-index` | Yes | MIT |
| **ChromaDB** | Vector store | `pip install chromadb` | Yes | Apache 2.0 |
| **Azure DevOps SDK** | Boards/Wiki/Repos API | `pip install azure-devops` | Yes | MIT |
| **Azure CLI** | Azure authentication | `brew install azure-cli` | Yes | MIT |
| **Rich** | Terminal UI | `pip install rich` | Yes | MIT |
| **Click** | CLI framework | `pip install click` | Yes | BSD |
| **GitPython** | Git operations | `pip install gitpython` | Yes | BSD |
| **Pydantic** | Config validation | `pip install pydantic` | Yes | MIT |
| **VS Code** | IDE | Already installed | Yes | MIT |

**Total cost: $0** (all open source, all run locally)

Cloud LLM is optional — only needed if local models aren't sufficient for complex architecture decisions.

---

# QUICK REFERENCE — All Commands

```bash
# Setup
pdlc init --mode microservices|standalone     # Initialize PDLC
pdlc discover --auto                          # Auto-discover services (brownfield)
pdlc service add --name X --repo Y --tech Z   # Register a service manually
pdlc index --all                              # Index all services for RAG
pdlc index --service auth-service             # Index one service
pdlc status                                   # Check configuration

# Phase 1: Requirements
pdlc requirements --input file.md             # Generate BRD/FRD from input
pdlc requirements --interactive               # Interactive requirements gathering
pdlc requirements --transcript meeting.txt    # From meeting transcript

# Phase 2: Design
pdlc design --epic 4500                       # Design for an epic
pdlc design --story 4521                      # Design for a story

# Phase 3: Code (The Main Command)
pdlc run --story 4521                         # Full flow: analyze → spec → code → PR
pdlc run --story 4521 --interactive           # Step-by-step with approvals
pdlc run --story 4521 --services auth,notif   # Only specific services
pdlc run --describe "Add password reset"      # From description (creates story)

# Maintenance
pdlc reindex --service auth-service           # Re-index after manual changes
pdlc reindex --all                            # Re-index everything
pdlc registry show                            # Show service registry
pdlc registry update                          # Re-scan and update registry
```
