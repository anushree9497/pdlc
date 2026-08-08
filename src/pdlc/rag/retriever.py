"""RAG retrieval — query indexed code and docs for relevant context."""

from __future__ import annotations

import logging
from pathlib import Path

import chromadb
from llama_index.core import VectorStoreIndex
from llama_index.core import Settings
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from pdlc.config import LlmConfig

logger = logging.getLogger(__name__)


def _load_index(
    index_dir: str | Path,
    collection_name: str,
    llm_config: LlmConfig,
) -> VectorStoreIndex:
    """Load an existing ChromaDB-backed index."""
    index_dir = Path(index_dir)
    Settings.embed_model = OllamaEmbedding(
        model_name=llm_config.embed_model,
        base_url=llm_config.ollama_host,
    )
    chroma_client = chromadb.PersistentClient(path=str(index_dir / "chromadb"))
    collection = chroma_client.get_collection(name=collection_name)
    vector_store = ChromaVectorStore(chroma_collection=collection)
    return VectorStoreIndex.from_vector_store(vector_store)


def retrieve_context(
    query: str,
    collection_name: str,
    index_dir: str | Path,
    llm_config: LlmConfig,
    top_k: int = 10,
) -> str:
    """Retrieve relevant code/doc chunks for a query.

    Returns a formatted string with file paths and content, ready
    to be injected into a prompt.  This is the core token-saving
    mechanism — only relevant chunks are sent to the LLM, not the
    full codebase.
    """
    index = _load_index(index_dir, collection_name, llm_config)
    retriever = index.as_retriever(similarity_top_k=top_k)
    nodes = retriever.retrieve(query)

    if not nodes:
        logger.warning("No results for query '%s' in '%s'", query, collection_name)
        return ""

    parts: list[str] = []
    for node in nodes:
        meta = node.metadata
        rel_path = meta.get("relative_path", "unknown")
        score = f"{node.score:.3f}" if node.score else "n/a"
        parts.append(
            f"--- {rel_path} (relevance: {score}) ---\n{node.text}\n"
        )

    context = "\n".join(parts)
    logger.info(
        "Retrieved %d chunks (%d chars) for '%s' from '%s'",
        len(nodes),
        len(context),
        query[:60],
        collection_name,
    )
    return context


def retrieve_patterns(
    collection_name: str,
    index_dir: str | Path,
    llm_config: LlmConfig,
) -> str:
    """Retrieve coding patterns and conventions for a service.

    Searches for architecture patterns, naming conventions, and
    existing implementations to use as few-shot examples for Copilot.
    """
    queries = [
        "architecture pattern controller service repository",
        "dependency injection service registration",
        "error handling middleware exception",
        "validation pattern",
        "unit test pattern",
    ]
    all_context: list[str] = []
    for q in queries:
        ctx = retrieve_context(q, collection_name, index_dir, llm_config, top_k=3)
        if ctx:
            all_context.append(f"## Pattern: {q}\n{ctx}")

    return "\n\n".join(all_context)
