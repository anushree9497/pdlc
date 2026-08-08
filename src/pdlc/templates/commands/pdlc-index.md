---
name: sp.pdlc-index
description: Index the repository code into ChromaDB for smart context retrieval (token optimization).
---

# Code Indexer

Index repository code into ChromaDB for RAG context retrieval.

## Instructions

1. Use the **pdlc-rag MCP** tool `index_repository` to index the current repo.
   - Pass `repo_dir` as the current directory
   - Pass `reindex: true` to rebuild from scratch if needed

2. The tool will:
   - Scan .cs, .csproj, .json, .yaml, .razor files
   - Skip bin/, obj/, node_modules/, .git/
   - Use language-aware code splitting for C#
   - Generate embeddings via Ollama (local + free)
   - Store in ChromaDB at `.pdlc/index/`

3. Show the result to the user.

4. Tell user: "Index complete. Use `/sp.pdlc-patterns` to extract coding patterns, or context will be used automatically during `/sp.implement`."

## When to Use
- After cloning a new service repo
- After major code changes
- When `/sp.implement` gives generic results (needs better context)

## Why
Sends only relevant code snippets to Copilot instead of the entire repo. Reduces token usage by 95%+.
