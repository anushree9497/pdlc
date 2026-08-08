"""Documenter agent — generates documentation for existing codebases.

Scans a .NET (or any) repo and produces:
  - Service overview README
  - API documentation (endpoints, request/response)
  - Architecture summary (layers, patterns, key classes)
  - Coding conventions guide
  - Onboarding guide for new developers

This runs during brownfield Phase 0 (discovery) and can be
re-run anytime to update documentation after major changes.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from llama_index.llms.ollama import Ollama

from pdlc.config import LlmConfig, PdlcConfig, ServiceInfo
from pdlc.rag.retriever import retrieve_context

logger = logging.getLogger(__name__)


SERVICE_DOC_PROMPT = """\
You are a technical writer documenting a .NET microservice for new developers.
Analyze the following code snippets from the service and generate clear documentation.

SERVICE NAME: {service_name}
TECH STACK: {tech}
DESCRIPTION: {description}

CODE SAMPLES FROM THIS REPO:
{code_context}

Generate the following documentation in Markdown:

# {service_name} — Developer Guide

## Overview
- What this service does (2-3 sentences)
- What business domain it belongs to

## Tech Stack
- Language / framework version
- Database (if found in code)
- Key NuGet packages / dependencies

## Architecture
- Architecture pattern (MVC, Clean Architecture, CQRS, etc.)
- Layer structure (Controllers → Services → Repositories → Database)
- Dependency injection setup

## API Endpoints
For each endpoint found in controllers:
- HTTP method + route
- What it does
- Request body (if any)
- Response format

## Key Classes
- List the main classes and their responsibilities
- How they relate to each other

## Coding Patterns
- How are new endpoints added? (step by step)
- How is validation done?
- How are errors handled?
- How are tests structured?

## How to Run Locally
- Prerequisites
- Build command
- Run command
- Test command

## How to Add a New Feature
Step-by-step guide for a new developer:
1. Where to add a new endpoint
2. Where to add business logic
3. Where to add data access
4. Where to add tests
5. What to update in DI registration

Be specific. Reference actual file paths and class names from the code samples.
"""


API_DOC_PROMPT = """\
Analyze these controller/route files and generate an OpenAPI-style API reference.

CODE:
{code_context}

For each endpoint, document:
- HTTP Method + Route (e.g., POST /api/auth/login)
- Description
- Request headers (e.g., Authorization)
- Request body (JSON schema with types)
- Response body (JSON schema with types)
- Status codes (200, 400, 401, 404, 500)
- Example request and response

Format as Markdown.
"""


def generate_service_documentation(
    service: ServiceInfo,
    config: PdlcConfig,
    repo_path: str | Path,
) -> dict[str, str]:
    """Generate full documentation for a service.

    Returns a dict of document name → markdown content.
    """
    repo_path = Path(repo_path)
    llm = Ollama(
        model=config.llm.reasoning_model,
        base_url=config.llm.ollama_host,
        request_timeout=config.llm.request_timeout,
    )

    docs: dict[str, str] = {}

    # Get broad code context for overview
    overview_context = ""
    try:
        overview_context = retrieve_context(
            query="main entry point startup program controller service repository",
            collection_name=service.name,
            index_dir=config.index_dir,
            llm_config=config.llm,
            top_k=15,
        )
    except Exception:
        logger.info("No index for %s — reading files directly", service.name)
        overview_context = _read_key_files(repo_path)

    # 1. Service Overview / Developer Guide
    prompt = SERVICE_DOC_PROMPT.format(
        service_name=service.name,
        tech=service.tech,
        description=service.description,
        code_context=overview_context,
    )
    response = llm.complete(prompt)
    docs["README.md"] = response.text.strip()

    # 2. API Documentation
    api_context = ""
    try:
        api_context = retrieve_context(
            query="controller route endpoint API HTTP GET POST PUT DELETE",
            collection_name=service.name,
            index_dir=config.index_dir,
            llm_config=config.llm,
            top_k=10,
        )
    except Exception:
        api_context = _read_controllers(repo_path)

    if api_context:
        api_prompt = API_DOC_PROMPT.format(code_context=api_context)
        api_response = llm.complete(api_prompt)
        docs["API-REFERENCE.md"] = api_response.text.strip()

    return docs


def save_documentation(
    docs: dict[str, str],
    repo_path: str | Path,
) -> list[Path]:
    """Save generated documentation to the repo's docs folder."""
    repo_path = Path(repo_path)
    docs_dir = repo_path / "docs"
    docs_dir.mkdir(exist_ok=True)

    saved: list[Path] = []
    for filename, content in docs.items():
        path = docs_dir / filename
        path.write_text(content, encoding="utf-8")
        saved.append(path)
        logger.info("Documentation saved: %s", path)

    return saved


def _read_key_files(repo_path: Path) -> str:
    """Read key .NET project files when no RAG index is available."""
    patterns = [
        "Program.cs", "Startup.cs",
        "**/Controllers/*.cs",
        "**/Services/*.cs",
        "**/Repositories/*.cs",
        "*.csproj",
        "appsettings.json",
    ]
    content_parts: list[str] = []

    for pattern in patterns:
        for f in repo_path.glob(pattern):
            if ".git" in str(f) or "bin" in str(f) or "obj" in str(f):
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
                if len(text) > 3000:
                    text = text[:3000] + "\n... (truncated)"
                content_parts.append(f"--- {f.relative_to(repo_path)} ---\n{text}\n")
            except Exception:
                pass

    return "\n".join(content_parts[:20])


def _read_controllers(repo_path: Path) -> str:
    """Read controller files for API documentation."""
    content_parts: list[str] = []
    for f in repo_path.rglob("*Controller*.cs"):
        if ".git" in str(f) or "bin" in str(f) or "obj" in str(f):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
            content_parts.append(f"--- {f.relative_to(repo_path)} ---\n{text}\n")
        except Exception:
            pass
    return "\n".join(content_parts[:10])
