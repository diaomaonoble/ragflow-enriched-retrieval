---
name: ragflow-enriched-retrieval
description: Standard zero-pollution RAGFlow ingestion (clean body + doc-level meta_fields) and two-step enriched retrieval with exact citations.
---

# RAGFlow Two-Step Enriched Retrieval Skill

## Core Principles
1. **Never inject `[Title | Author]` prefixes inside chunk text**: overlapping chunks duplicate headers and pollute embeddings.
2. **Ingest clean text → PUT `meta_fields` → Parse**: store `title`, `author`, `year`, `source` strictly at document metadata level.
3. **Two-step retrieval**: query `/api/v1/retrieval` with `page_size` (note: some RAGFlow builds ignore `top_k` and default to 30), then batch-fetch and cache `meta_fields` per `document_id` and stitch exact citations back on display.

## Commands
```bash
# Search
python -m ragflow_enriched.cli search "your question" --top-k 5

# Clean ingest
python -m ragflow_enriched.cli ingest ./doc.txt --title "Book Title" --author "Author" --year 2025
```
