"""Story analyzer — identifies affected services and generates sub-tasks."""

from __future__ import annotations

import json
import logging
from typing import Any

from llama_index.llms.ollama import Ollama

from pdlc.config import PdlcConfig, ServiceInfo
from pdlc.rag.retriever import retrieve_context

logger = logging.getLogger(__name__)

ANALYZE_PROMPT = """\
You are a software architect analyzing a user story to determine which \
microservices need changes.

SERVICE REGISTRY:
{registry}

USER STORY:
Title: {title}
Description: {description}
Acceptance Criteria: {acceptance_criteria}

DESIGN CONTEXT (from existing documentation):
{design_context}

Analyze this story and return a JSON array of affected services. For each:
{{
  "service": "<service name from registry>",
  "impact": "PRIMARY | SECONDARY | MINOR",
  "summary": "<one-line summary of changes needed>",
  "changes": "<detailed description: new endpoints, modified logic, new entities, etc.>",
  "new_files": ["<list of files to create>"],
  "modified_files": ["<list of existing files to modify>"],
  "depends_on": ["<other affected services this depends on>"]
}}

Rules:
- Only include services from the registry.
- PRIMARY = main business logic changes. SECONDARY = supporting changes. MINOR = config/routing only.
- Be specific about file paths using the service's tech stack conventions.
- Return ONLY the JSON array, no other text.
"""


def _format_registry(services: list[ServiceInfo]) -> str:
    lines: list[str] = []
    for svc in services:
        lines.append(f"\n### {svc.name}")
        lines.append(f"  Tech: {svc.tech}")
        lines.append(f"  Description: {svc.description}")
        if svc.framework:
            lines.append(f"  Framework: {svc.framework}")
        if svc.exposes:
            lines.append(f"  Exposes: {', '.join(svc.exposes)}")
        if svc.consumes:
            lines.append(f"  Consumes: {', '.join(svc.consumes)}")
        if svc.patterns:
            patterns_str = ", ".join(f"{k}: {v}" for k, v in svc.patterns.items())
            lines.append(f"  Patterns: {patterns_str}")
    return "\n".join(lines)


def analyze_story(
    story: dict[str, Any],
    config: PdlcConfig,
) -> list[dict[str, Any]]:
    """Identify which services are affected by a user story.

    Uses the local LLM with RAG context from indexed design docs.
    Returns a list of affected-service dicts.
    """
    design_context = ""
    try:
        design_context = retrieve_context(
            query=f"{story['title']} {story.get('description', '')}",
            collection_name="design-docs",
            index_dir=config.index_dir,
            llm_config=config.llm,
            top_k=8,
        )
    except Exception:
        logger.info("No design-docs index found; proceeding without RAG context")

    prompt = ANALYZE_PROMPT.format(
        registry=_format_registry(config.services),
        title=story.get("title", ""),
        description=story.get("description", ""),
        acceptance_criteria=story.get("acceptance_criteria", ""),
        design_context=design_context or "(no indexed design docs available)",
    )

    llm = Ollama(
        model=config.llm.reasoning_model,
        base_url=config.llm.ollama_host,
        request_timeout=config.llm.request_timeout,
    )
    response = llm.complete(prompt)

    try:
        text = response.text.strip()
        start = text.index("[")
        end = text.rindex("]") + 1
        affected = json.loads(text[start:end])
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("Failed to parse LLM response: %s", exc)
        logger.debug("Raw response: %s", response.text)
        raise RuntimeError(
            "LLM returned unparseable output. Try re-running or use --interactive."
        ) from exc

    affected.sort(key=lambda s: {"PRIMARY": 0, "SECONDARY": 1, "MINOR": 2}.get(s.get("impact", ""), 3))

    logger.info(
        "Identified %d affected services: %s",
        len(affected),
        ", ".join(s["service"] for s in affected),
    )
    return affected
