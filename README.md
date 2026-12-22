# RAGFlow Enriched Retrieval (Zero-Pollution Metadata Pipeline)

> **Keep your RAG chunks 100% clean while still getting exact `[Title | Author Year]` citations on every answer.**  
> **RAGFlow 两步富化检索与元数据防污染入库管线：彻底解决切片重叠导致的来源标记污染 embedding 问题。**

## The Problem (为什么不要把书名/来源写进正文里？)

A common RAG anti-pattern is prepending `[Book Title | Author 2024]` to every paragraph before chunking. With sliding-window chunk overlap:
- Repeated citation headers flood token budgets and skew vector embeddings toward metadata instead of semantic content.
- Fixing a typo in author/year forces full re-chunking and re-embedding of the entire corpus.

## The Two-Step Enriched Pipeline (两步富化方案)

```text
Ingestion:   Clean TXT/MD ──► Upload ──► PUT doc-level meta_fields ──► DeepDOC Parse
                                          (title, author, year, source)

Retrieval:   User Query ──► Step 1: POST /api/v1/retrieval (100% clean chunks)
                        ──► Step 2: Cached GET /documents?id=... (doc meta_fields)
                        ──► Output: "[Title | Author Year] <exact chunk content>"
```

## Quick Start

```bash
git clone https://github.com/diaomaonoble/ragflow-enriched-retrieval.git
cd ragflow-enriched-retrieval
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your RAGFLOW_BASE_URL, RAGFLOW_API_KEY, RAGFLOW_DATASET_ID

# Run offline unit tests
python -m unittest discover -s tests -v

# Clean ingest
python -m ragflow_enriched.cli --env-file .env ingest ./sample.txt --title "Design Guide" --author "Jane Doe" --year 2025

# Two-step enriched search
python -m ragflow_enriched.cli --env-file .env search "retrieval architecture" --top-k 5
```

> **交给 AI 自动接入你的 RAGFlow 知识库？** 直接复制 [PROMPTS_FOR_AI.md](./PROMPTS_FOR_AI.md)。

## License
MIT
