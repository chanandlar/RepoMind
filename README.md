# askcodebase

Chat with any GitHub codebase from your terminal using hybrid RAG.

```bash
pip install askcodebase
```

## Usage

```bash
# Index a repository (runs in background after phase 1)
askcodebase ingest https://github.com/owner/repo

# Ask questions about it
askcodebase chat https://github.com/owner/repo "How is authentication handled?"
askcodebase chat https://github.com/owner/repo "Where are database migrations defined?"
```

## How it works

**Ingestion** happens in two phases:

- **Phase 1** — fetches priority files (README, config, entry points) and indexes them immediately so you can start chatting right away
- **Phase 2** — runs in the background, indexing all source files and GitHub issues

**Retrieval** uses hybrid search combining:

- BM25 (keyword matching) for exact terms and identifiers
- Semantic search (sentence-transformers) for meaning and context
- RRF (Reciprocal Rank Fusion) to merge results from both

**Contextual retrieval** — each chunk is enriched with LLM-generated context before embedding, so the model understands where in the codebase each chunk lives.

**Generation** — top chunks are passed to an LLM via OpenRouter to produce a grounded answer.

## Setup

Create a `.env` file in your working directory:

```env
GITHUB_TOKEN=your_github_token
OPENROUTER_API_KEY=your_openrouter_key
```

- `GITHUB_TOKEN` — [GitHub personal access token](https://github.com/settings/tokens) (read access is enough)
- `OPENROUTER_API_KEY` — from [openrouter.ai](https://openrouter.ai)

## Requirements

- Python 3.12+
- ChromaDB data is stored locally at `./chroma_store/`
