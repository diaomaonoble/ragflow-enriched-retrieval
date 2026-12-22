"""Core client implementing RAGFlow Two-Step Enriched Retrieval.

Why Two-Step Enrichment?
------------------------
Embedding source headers (e.g. "[Book Title | Author 1999]") at the start of every line or
chunk pollutes vector embeddings during overlapping chunk splits and degrades recall.

Instead:
  1. Ingest 100% clean body text into RAGFlow chunks.
  2. Attach structured provenance (title, author, year, source_url, etc.) to document-level
     `meta_fields` via PUT `/api/v1/datasets/{dataset_id}/documents/{doc_id}`.
  3. At query time:
       Step 1: POST `/api/v1/retrieval` to retrieve clean semantic chunks.
       Step 2: Batch/cached GET `/api/v1/datasets/{dataset_id}/documents?id={doc_id}` for `meta_fields`.
       Step 3: Stitch exact human-readable citations onto every returned chunk.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


@dataclass(frozen=True)
class RagflowConfig:
    base_url: str
    api_key: str
    dataset_id: str
    timeout: int = 30

    @classmethod
    def from_env(cls, env_file: str | Path | None = None) -> "RagflowConfig":
        file_vars: dict[str, str] = {}
        if env_file:
            p = Path(env_file)
            if p.is_file():
                for raw in p.read_text(encoding="utf-8-sig").splitlines():
                    line = raw.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        file_vars[k.strip()] = v.strip().strip('"').strip("'")

        def get(key: str, default: str = "") -> str:
            return os.environ.get(key) or file_vars.get(key) or default

        base_url = get("RAGFLOW_BASE_URL", "http://localhost").rstrip("/")
        api_key = get("RAGFLOW_API_KEY")
        dataset_id = get("RAGFLOW_DATASET_ID")
        if not api_key:
            raise ValueError("Missing RAGFLOW_API_KEY (set env var or pass --env-file)")
        return cls(base_url=base_url, api_key=api_key, dataset_id=dataset_id)


def format_citation(meta: dict[str, Any], max_author_len: int = 18) -> str:
    """Format document-level meta_fields into a crisp citation tag."""
    title = str(meta.get("title") or meta.get("book_title") or meta.get("name") or "Untitled").strip()
    author = str(meta.get("author") or meta.get("author_name") or "-").strip()
    year = str(meta.get("year") or meta.get("publication_year") or meta.get("date") or "?").strip()

    if len(author) > max_author_len:
        sep = "、" if "、" in author else ("," if "," in author else " ")
        author = author.split(sep)[0].strip() + " et al."
    return f"[{title} | {author} {year}]"


class RagflowEnrichedClient:
    def __init__(self, config: RagflowConfig, session: requests.Session | None = None) -> None:
        self.config = config
        self.session = session or requests.Session()
        self._doc_meta_cache: dict[tuple[str, str], dict[str, Any]] = {}

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.config.api_key}"}

    def get_document_meta(self, doc_id: str, dataset_id: str | None = None) -> dict[str, Any]:
        ds_id = dataset_id or self.config.dataset_id
        cache_key = (ds_id, doc_id)
        if cache_key in self._doc_meta_cache:
            return self._doc_meta_cache[cache_key]

        url = f"{self.config.base_url}/api/v1/datasets/{ds_id}/documents"
        resp = self.session.get(url, headers=self._headers, params={"id": doc_id}, timeout=self.config.timeout)
        resp.raise_for_status()
        payload = resp.json()
        meta: dict[str, Any] = {}
        data = payload.get("data")
        if isinstance(data, dict):
            docs = data.get("docs")
            if isinstance(docs, list) and docs:
                meta = docs[0].get("meta_fields") or {}
            elif isinstance(data.get("meta_fields"), dict):
                meta = data["meta_fields"]
        self._doc_meta_cache[cache_key] = meta
        return meta

    def set_document_meta(self, doc_id: str, meta_fields: dict[str, Any], dataset_id: str | None = None) -> dict[str, Any]:
        ds_id = dataset_id or self.config.dataset_id
        url = f"{self.config.base_url}/api/v1/datasets/{ds_id}/documents/{doc_id}"
        resp = self.session.put(
            url,
            headers={**self._headers, "Content-Type": "application/json"},
            json={"meta_fields": meta_fields},
            timeout=self.config.timeout,
        )
        resp.raise_for_status()
        self._doc_meta_cache[(ds_id, doc_id)] = meta_fields
        return resp.json()

    def upload_clean_document(
        self,
        file_path: str | Path,
        meta_fields: dict[str, Any] | None = None,
        trigger_parse: bool = True,
        dataset_id: str | None = None,
    ) -> dict[str, Any]:
        """Standard 3-step zero-pollution ingest: Upload clean file -> PUT meta_fields -> Parse."""
        ds_id = dataset_id or self.config.dataset_id
        if not ds_id:
            raise ValueError("dataset_id is required")
        fp = Path(file_path)
        upload_url = f"{self.config.base_url}/api/v1/datasets/{ds_id}/documents"
        with fp.open("rb") as fh:
            resp = self.session.post(
                upload_url,
                headers=self._headers,
                files={"file": (fp.name, fh)},
                timeout=max(self.config.timeout, 120),
            )
        resp.raise_for_status()
        res = resp.json()
        docs = res.get("data") or []
        doc_id = docs[0]["id"] if isinstance(docs, list) and docs else None
        if not doc_id:
            raise RuntimeError(f"Upload returned no document id: {res}")

        if meta_fields:
            self.set_document_meta(doc_id, meta_fields, dataset_id=ds_id)
        if trigger_parse:
            parse_url = f"{self.config.base_url}/api/v1/datasets/{ds_id}/chunks"
            p_resp = self.session.post(
                parse_url,
                headers={**self._headers, "Content-Type": "application/json"},
                json={"document_ids": [doc_id]},
                timeout=self.config.timeout,
            )
            p_resp.raise_for_status()
        return {"doc_id": doc_id, "dataset_id": ds_id, "meta_fields": meta_fields or {}, "parse_triggered": trigger_parse}

    def enriched_search(
        self,
        query: str,
        top_k: int = 5,
        similarity_cutoff: float = 0.0,
        dataset_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Two-step enriched retrieval (uses `page_size` to avoid RAGFlow top_k quirks)."""
        ds_ids = dataset_ids or ([self.config.dataset_id] if self.config.dataset_id else [])
        if not ds_ids:
            raise ValueError("At least one dataset_id is required")

        payload = {
            "dataset_ids": ds_ids,
            "question": query,
            "page_size": max(top_k * 3, 10),
        }
        resp = self.session.post(
            f"{self.config.base_url}/api/v1/retrieval",
            headers={**self._headers, "Content-Type": "application/json"},
            json=payload,
            timeout=self.config.timeout,
        )
        resp.raise_for_status()
        chunks = (resp.json().get("data") or {}).get("chunks") or []

        enriched: list[dict[str, Any]] = []
        for ch in chunks:
            sim = float(ch.get("similarity") or 0.0)
            if sim < similarity_cutoff:
                continue
            doc_id = str(ch.get("document_id") or "")
            ds_id = str(ch.get("dataset_id") or ds_ids[0])
            meta = self.get_document_meta(doc_id, dataset_id=ds_id) if doc_id else {}
            if not meta and ch.get("document_keyword"):
                meta = {"title": ch["document_keyword"]}
            citation = format_citation(meta)
            content = str(ch.get("content") or "").strip()
            enriched.append(
                {
                    "content": content,
                    "citation": citation,
                    "display": f"{citation} {content}",
                    "doc_id": doc_id,
                    "dataset_id": ds_id,
                    "chunk_id": ch.get("id") or ch.get("chunk_id") or "",
                    "similarity": sim,
                    "meta_fields": meta,
                }
            )
        enriched.sort(key=lambda x: x["similarity"], reverse=True)
        return enriched[:top_k]
