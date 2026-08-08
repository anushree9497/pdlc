"""PDLC RAG MCP Server — exposes code indexing and search tools to Copilot.

Runs as a stdio MCP server. Copilot calls these tools to index code
and search for relevant context, reducing token usage by 95%+.

Configure in .mcp.json:
  {
    "servers": {
      "pdlc-rag": {
        "command": "python",
        "args": ["-m", "pdlc.mcp.rag_server"]
      }
    }
  }
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    "pdlc-rag",
    description="Code indexing and RAG search tools — index .NET repos into ChromaDB and search for relevant context",
)


def _get_llm_config():
    """Load LLM config from .pdlc/config.yaml or defaults."""
    import os
    import yaml

    config = {
        "embed_model": os.getenv("PDLC_EMBED_MODEL", "nomic-embed-text"),
        "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    }

    config_path = Path(".pdlc/config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}
        llm = data.get("llm", {})
        if not os.getenv("PDLC_EMBED_MODEL") and "embed_model" in llm:
            config["embed_model"] = llm["embed_model"]
        if not os.getenv("OLLAMA_HOST") and "ollama_host" in llm:
            config["ollama_host"] = llm["ollama_host"]

    return config


@mcp.tool()
def index_repository(repo_dir: str = ".", collection: str = "", reindex: bool = False) -> str:
    """Index a repository's code into ChromaDB for smart context retrieval.

    Scans .cs, .csproj, .json, .yaml, .razor files. Uses language-aware
    code splitting for C#. Generates embeddings via Ollama (local, free).

    Args:
        repo_dir: Directory to index. Defaults to current directory.
        collection: Collection name. Defaults to folder name.
        reindex: Drop existing index and rebuild from scratch.

    Returns:
        JSON with indexing results.
    """
    from pdlc.config import LlmConfig
    from pdlc.rag.indexer import index_repo, reindex_repo

    llm_cfg = _get_llm_config()
    lc = LlmConfig(embed_model=llm_cfg["embed_model"], ollama_host=llm_cfg["ollama_host"])

    repo_path = Path(repo_dir).resolve()
    if not collection:
        collection = repo_path.name

    index_dir = ".pdlc/index"

    try:
        fn = reindex_repo if reindex else index_repo
        fn(str(repo_path), index_dir, collection, lc)
        logger.info("Indexed '%s' -> %s", collection, index_dir)
        return json.dumps({
            "status": "success",
            "collection": collection,
            "index_dir": index_dir,
            "repo_dir": str(repo_path),
        })
    except FileNotFoundError as e:
        return json.dumps({"status": "error", "message": str(e)})
    except Exception as e:
        logger.error("Indexing failed: %s", e)
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def search_code(query: str, collection: str = "", top_k: int = 10) -> str:
    """Search indexed code for relevant context. Returns the most relevant
    code snippets instead of sending the entire codebase to the LLM.

    This is the core token-saving mechanism — typically reduces token
    usage by 95%+ compared to sending the full repo.

    Args:
        query: What to search for (e.g., 'controller pattern', 'authentication middleware').
        collection: Collection to search. Defaults to current folder name.
        top_k: Number of results to return. Default 10.

    Returns:
        Formatted code snippets with file paths and relevance scores.
    """
    from pdlc.config import LlmConfig
    from pdlc.rag.retriever import retrieve_context

    llm_cfg = _get_llm_config()
    lc = LlmConfig(embed_model=llm_cfg["embed_model"], ollama_host=llm_cfg["ollama_host"])

    if not collection:
        collection = Path.cwd().name

    index_dir = ".pdlc/index"

    try:
        context = retrieve_context(query, collection, index_dir, lc, top_k)
        if context:
            return context
        return "No results found. Make sure the repository has been indexed with the index_repository tool."
    except Exception as e:
        logger.error("Search failed: %s", e)
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def get_coding_patterns(collection: str = "") -> str:
    """Extract coding patterns from the indexed codebase.

    Searches for common .NET patterns: DI registration, controller conventions,
    repository pattern, CQRS, error handling, validation, testing.

    Use these as guardrails so generated code matches existing style.

    Args:
        collection: Collection name. Defaults to current folder name.

    Returns:
        Formatted patterns with real code examples from the repo.
    """
    from pdlc.config import LlmConfig
    from pdlc.rag.retriever import retrieve_patterns

    llm_cfg = _get_llm_config()
    lc = LlmConfig(embed_model=llm_cfg["embed_model"], ollama_host=llm_cfg["ollama_host"])

    if not collection:
        collection = Path.cwd().name

    index_dir = ".pdlc/index"

    try:
        patterns = retrieve_patterns(collection, index_dir, lc)
        if patterns:
            return patterns
        return "No patterns found. Make sure the repository has been indexed first."
    except Exception as e:
        logger.error("Pattern extraction failed: %s", e)
        return json.dumps({"status": "error", "message": str(e)})


if __name__ == "__main__":
    mcp.run()
