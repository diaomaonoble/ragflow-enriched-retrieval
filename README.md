# RAGFlow Enriched Retrieval (Zero-Pollution Metadata Pipeline)

<!-- DIRECT_DOWNLOAD_START -->
## 📦 官方免 Git 直链下载（国内朋友可直接下载压缩包，带防篡改 SHA-256 校验）

- **Release 发布页**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/tag/v1.0.0
- **压缩包直链（10 KB）**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/download/v1.0.0/RAGFlow-Enriched-Retrieval-v1.0.0.zip
- **校验文件直链**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/download/v1.0.0/CHECKSUMS.sha256
- **整包 SHA-256**：`F5CAE32FBD978295CC8543092ADFB4BE53D2372C76212C514DD50D174E42056E`

> **免折腾提示**：不需要会用 `git`！直接点上方压缩包直链下载（若网络访问 GitHub 较慢，可开代理或用常用下载器拉取），**落盘后先核对 SHA-256 严格等于 `F5CAE32FBD978295CC8543092ADFB4BE53D2372C76212C514DD50D174E42056E`** 再解压；然后把整个解压目录交给你的本机 AI（Claude Code / Antigravity / Cursor / Codex / Hermes / Trae）并复制下方提示词即可全自动跑通！
<!-- DIRECT_DOWNLOAD_END -->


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

## ⭐ 支持与交流

如果这个工具帮你省下了时间，欢迎顺手点一下右上角的 **⭐ Star** 收藏防走丢，也让更多有需要的朋友看到！  
遇到问题或有改进想法，欢迎直接提 [Issue](https://github.com/diaomaonoble/ragflow-enriched-retrieval/issues) 或 PR。

## License
MIT
