# 给 AI 的精准接手提示词（PROMPTS_FOR_AI）

<!-- DIRECT_DOWNLOAD_START -->
## 📦 官方免 Git 直链下载（国内朋友可直接下载压缩包，带防篡改 SHA-256 校验）

- **Release 发布页**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/tag/v1.0.0
- **压缩包直链（10 KB）**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/download/v1.0.0/RAGFlow-Enriched-Retrieval-v1.0.0.zip
- **校验文件直链**：https://github.com/diaomaonoble/ragflow-enriched-retrieval/releases/download/v1.0.0/CHECKSUMS.sha256
- **整包 SHA-256**：`F5CAE32FBD978295CC8543092ADFB4BE53D2372C76212C514DD50D174E42056E`

> **免折腾提示**：不需要会用 `git`！直接点上方压缩包直链下载（若网络访问 GitHub 较慢，可开代理或用常用下载器拉取），**落盘后先核对 SHA-256 严格等于 `F5CAE32FBD978295CC8543092ADFB4BE53D2372C76212C514DD50D174E42056E`** 再解压；然后把整个解压目录交给你的本机 AI（Claude Code / Antigravity / Cursor / Codex / Hermes / Trae）并复制下方提示词即可全自动跑通！
<!-- DIRECT_DOWNLOAD_END -->


> 适用对象：Claude Code、Antigravity、Hermes、Cursor、Codex 等 AI Agent。

---

## 场景一：接入我的 RAGFlow 实例并跑通两步富化检索

```text
请帮我部署开源项目 ragflow-enriched-retrieval 并接入我的 RAGFlow 知识库：
- 仓库地址：https://github.com/diaomaonoble/ragflow-enriched-retrieval

请按以下顺序操作：
1. 克隆仓库并安装依赖，先跑通离线单元测试：`python -m unittest discover -s tests -v`。
2. 复制 `.env.example` 为 `.env`（绝不要把 `.env` 提交到 git），让我填入 `RAGFLOW_BASE_URL`、`RAGFLOW_API_KEY` 和 `RAGFLOW_DATASET_ID`。
3. 帮我测试一次检索：`python -m ragflow_enriched.cli --env-file .env search "<测试问题>" --top-k 5`，确认返回的每条 chunk 都带准确来源标记且正文干净无重复头污染。
```

---

## 场景二：批量将干净文档入库并自动补全文档级 `meta_fields`

```text
请使用 `ragflow-enriched-retrieval` 的零污染入库规范，把目录 `<你的文档目录>` 里的文档批量导入我的 RAGFlow 知识库：
1. 严禁往文档正文里插入书名/作者行首标记（保持 chunk 100% 干净）。
2. 为每篇文档提取可读标题（非乱码文件名）、真实作者和真实年份，调用 `upload_clean_document(...)` 按「上传干净正文 → PUT meta_fields → 触发解析」三步入库。
3. 入库完成后抽检 3 条查询，核对返回的 `[Title | Author Year]` 引用是否与原文档完全一致。
```

---

> ⭐ **跑通后觉得好用？** 欢迎顺手给仓库 [diaomaonoble/ragflow-enriched-retrieval](https://github.com/diaomaonoble/ragflow-enriched-retrieval) 点个右上角 **Star** 收藏防走丢，后续发新版也能第一时间找到！
