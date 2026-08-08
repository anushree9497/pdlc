# AI-PDLC CLI

Spec-driven development lifecycle automation for Azure DevOps microservices.

## Two Ways to Use PDLC

### Way 1: Inside Copilot Chat (Recommended — Daily Work)

You already have Azure DevOps MCP connected. Add PDLC MCP alongside it.
The developer never leaves Copilot Chat.

```
Developer: "What's user story 4521?"
Copilot:   → Azure DevOps MCP fetches the story
           "Story #4521: As a user, I want to reset my password via email..."

Developer: "Which services are affected?"
Copilot:   → PDLC MCP analyze_story()
           "3 services: auth-service (PRIMARY), notification-service (SECONDARY)..."

Developer: "Generate the spec for auth-service"
Copilot:   → PDLC MCP generate_spec()
           "Here's the spec: create PasswordResetService, modify AuthController..."

Developer: "Now implement it following the spec"
Copilot:   → Generates code directly in Visual Studio editor

Developer: "Run scans"
Copilot:   → PDLC MCP run_scans()
           "2 SonarQube issues found. Fixing..."
           → Fixes the code automatically

Developer: "Create a PR"
Copilot:   → PDLC MCP create_pr()
           "✓ PR #87 created: https://dev.azure.com/..."
```

### Way 2: From Terminal (Automated Mode — No Human Until PR)

For fully automated code generation where Aider writes code, runs scans,
auto-fixes findings, and opens Visual Studio only for final review.

```
pdlc run --story 4521 --auto
```

## Prerequisites

```bash
# Python 3.11+
brew install python@3.12      # macOS
winget install Python.Python.3.12  # Windows

# Ollama (local LLM — free)
curl -fsSL https://ollama.com/install.sh | sh  # macOS/Linux
# Windows: download from https://ollama.com/download

ollama pull llama3:8b
ollama pull deepseek-coder-v2:16b
ollama pull nomic-embed-text

# Azure CLI
brew install azure-cli         # macOS
winget install Microsoft.AzureCLI   # Windows
az extension add --name azure-devops
```

## Install

```bash
pip install -e .
```

## Setup

```bash
# Environment variables
export AZURE_DEVOPS_ORG="https://dev.azure.com/YOUR_ORG"
export AZURE_DEVOPS_PROJECT="YOUR_PROJECT"
export AZURE_DEVOPS_PAT="your-pat-token"

# Initialize (Visual Studio is the default IDE)
pdlc init --mode microservices --ide visual-studio

# Register services
pdlc service add --name auth-service \
  --repo "https://dev.azure.com/org/proj/_git/auth-service" \
  --tech dotnet-8 --description "Authentication service"

# Or auto-discover all repos
pdlc discover --auto

# Index codebases for RAG
pdlc index --all

# Verify
pdlc status
```

## Usage

```bash
# Automated: Aider generates code, scans auto-fix, no human until PR
pdlc run --story 4521 --auto

# Reviewed: pause at each step, dev uses Copilot in Visual Studio
pdlc run --story 4521 --reviewed

# Target specific services
pdlc run --story 4521 --auto --services auth-service,notification-service

# Manual scan with auto-fix
pdlc scan --task 4522 --fix

# Create PR
pdlc pr --task 4522 --service auth-service
```

## MCP Server — Use PDLC Inside Copilot Chat

If you have Azure DevOps MCP already connected in GitHub Copilot, add PDLC as another MCP server. Then you never leave Copilot Chat.

### Setup

```bash
# Install pdlc
pip install -e .

# The MCP config is already in .mcp.json
# In Visual Studio / VS Code, add the MCP server:
#   Command: pdlc-mcp
#   No args needed
```

Or add manually to your MCP settings:

```json
{
  "pdlc": {
    "command": "pdlc-mcp",
    "args": []
  }
}
```

### Usage in Copilot Chat

```
You: "Which services are affected by story 4521?"
Copilot → calls pdlc.analyze_story(4521)
Copilot: "3 services: auth-service (PRIMARY), notification (SECONDARY)..."

You: "Generate the spec for auth-service"
Copilot → calls pdlc.generate_spec(4521, "auth-service")
Copilot: "Here's the spec: [files to create, patterns to follow...]"

You: "Now implement it"
Copilot: [generates code based on the spec]

You: "Run scans"
Copilot → calls pdlc.run_scans("auth-service")
Copilot: "2 SonarQube issues found. Fixing..."
Copilot: [fixes the code]

You: "Create a PR"
Copilot → calls pdlc.create_pull_request(...)
Copilot: "PR #87 created: https://dev.azure.com/..."
```

### Available MCP Tools

| Tool | What It Does |
|------|-------------|
| `analyze_story` | Identify affected services for a user story |
| `generate_spec` | Create implementation spec for a service |
| `get_service_registry` | List all services with tech stack and APIs |
| `get_code_context` | RAG search for relevant code snippets |
| `get_coding_patterns` | Get patterns and conventions for a service |
| `run_scans` | Trigger SonarQube + BlackDuck scans |
| `create_pull_request` | Create PR in Azure DevOps |
| `index_repository` | Index a repo for RAG |
| `pdlc_status` | Check PDLC configuration |

## Stack

| Component | Tool | Cost |
|-----------|------|------|
| MCP Server | FastMCP (Python) | Free |
| CLI | Python + Click + Rich | Free |
| Story analysis + spec gen | Ollama (Llama 3) | Free (local) |
| Code generation (auto) | Aider + Ollama (DeepSeek Coder V2) | Free (local) |
| Code generation (in Copilot) | GitHub Copilot in Visual Studio | Licensed |
| RAG / token optimization | LlamaIndex + ChromaDB | Free (local) |
| Azure DevOps | azure-devops Python SDK + MCP (existing) | Free |
| Scans | SonarQube + BlackDuck | Licensed |
