"""LlamaIndex-based code and document indexer using ChromaDB."""

from __future__ import annotations

import logging
from pathlib import Path

import chromadb
from llama_index.core import (
    SimpleDirectoryReader,
    StorageContext,
    VectorStoreIndex,
)
from llama_index.core.node_parser import CodeSplitter, SentenceSplitter
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core import Settings

from pdlc.config import LlmConfig

logger = logging.getLogger(__name__)

CODE_EXTENSIONS = {
    ".cs", ".java", ".py", ".ts", ".js", ".go", ".rs",
    ".json", ".yaml", ".yml", ".xml", ".csproj", ".sln",
    ".md", ".txt", ".razor", ".cshtml",
}

EXCLUDE_DIRS = {
    "node_modules", "bin", "obj", "dist", "build", ".git",
    "__pycache__", ".vs", ".idea", "packages", "vendor",
    "TestResults", "artifacts", ".nuget",
}

# LlamaIndex CodeSplitter language mapping
EXTENSION_TO_LANGUAGE = {
    ".cs": "c_sharp",
    ".java": "java",
    ".py": "python",
    ".ts": "typescript",
    ".js": "javascript",
    ".go": "go",
    ".rs": "rust",
}


def _get_embed_model(llm_config: LlmConfig) -> OllamaEmbedding:
    return OllamaEmbedding(
        model_name=llm_config.embed_model,
        base_url=llm_config.ollama_host,
    )


def _collect_files(repo_path: Path) -> list[str]:
    """Collect indexable files, skipping excluded dirs."""
    files: list[str] = []
    for p in repo_path.rglob("*"):
        if any(excl in p.parts for excl in EXCLUDE_DIRS):
            continue
        if p.is_file() and p.suffix in CODE_EXTENSIONS:
            files.append(str(p))
    return files


def index_repo(
    repo_path: str | Path,
    index_dir: str | Path,
    collection_name: str,
    llm_config: LlmConfig,
) -> VectorStoreIndex:
    """Index a repository's code and docs into ChromaDB.

    Uses a code-aware splitter for source files and a sentence splitter
    for markdown/text documentation.
    """
    repo_path = Path(repo_path)
    index_dir = Path(index_dir)
    index_dir.mkdir(parents=True, exist_ok=True)

    Settings.embed_model = _get_embed_model(llm_config)

    files = _collect_files(repo_path)
    if not files:
        logger.warning("No indexable files found in %s", repo_path)
        raise FileNotFoundError(f"No indexable files in {repo_path}")

    logger.info(
        "Indexing %d files from %s into collection '%s'",
        len(files),
        repo_path,
        collection_name,
    )

    reader = SimpleDirectoryReader(input_files=files)
    documents = reader.load_data()

    for doc in documents:
        rel = Path(doc.metadata.get("file_path", ""))
        try:
            rel = rel.relative_to(repo_path)
        except ValueError:
            pass
        doc.metadata["service"] = collection_name
        doc.metadata["relative_path"] = str(rel)

    code_docs = [
        d for d in documents
        if Path(d.metadata.get("file_path", "")).suffix
        not in {".md", ".txt"}
    ]
    text_docs = [
        d for d in documents
        if Path(d.metadata.get("file_path", "")).suffix in {".md", ".txt"}
    ]

    nodes = []
    if code_docs:
        # Group code files by language for proper parsing
        by_lang: dict[str, list] = {}
        for doc in code_docs:
            ext = Path(doc.metadata.get("file_path", "")).suffix
            lang = EXTENSION_TO_LANGUAGE.get(ext, "")
            by_lang.setdefault(lang, []).append(doc)

        for lang, lang_docs in by_lang.items():
            if lang:
                try:
                    parser = CodeSplitter(language=lang, chunk_lines=60, chunk_lines_overlap=10)
                    nodes.extend(parser.get_nodes_from_documents(lang_docs))
                    continue
                except Exception:
                    pass
            # Fallback for unsupported languages or config files
            fallback = SentenceSplitter(chunk_size=1024, chunk_overlap=128)
            nodes.extend(fallback.get_nodes_from_documents(lang_docs))

    if text_docs:
        text_parser = SentenceSplitter(chunk_size=512, chunk_overlap=64)
        nodes.extend(text_parser.get_nodes_from_documents(text_docs))

    chroma_client = chromadb.PersistentClient(path=str(index_dir / "chromadb"))
    collection = chroma_client.get_or_create_collection(name=collection_name)

    from llama_index.vector_stores.chroma import ChromaVectorStore

    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex(
        nodes=nodes,
        storage_context=storage_context,
    )

    logger.info(
        "Indexed %d nodes for '%s' → %s",
        len(nodes),
        collection_name,
        index_dir,
    )
    return index


def reindex_repo(
    repo_path: str | Path,
    index_dir: str | Path,
    collection_name: str,
    llm_config: LlmConfig,
) -> VectorStoreIndex:
    """Drop existing collection and re-index from scratch."""
    index_dir = Path(index_dir)
    chroma_client = chromadb.PersistentClient(path=str(index_dir / "chromadb"))
    try:
        chroma_client.delete_collection(name=collection_name)
        logger.info("Dropped existing collection '%s'", collection_name)
    except Exception:
        pass
    return index_repo(repo_path, index_dir, collection_name, llm_config)
