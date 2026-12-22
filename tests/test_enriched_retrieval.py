"""Offline mocked unit tests for RAGFlow Two-Step Enriched Retrieval."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ragflow_enriched.client import RagflowConfig, RagflowEnrichedClient, format_citation


class _FakeResp:
    def __init__(self, payload: dict):
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _FakeSession:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def post(self, url: str, **kwargs):
        self.calls.append(("POST", url))
        if url.endswith("/api/v1/retrieval"):
            return _FakeResp({
                "code": 0,
                "data": {
                    "chunks": [
                        {"id": "c1", "document_id": "d1", "content": "Clean body paragraph A.", "similarity": 0.91},
                        {"id": "c2", "document_id": "d1", "content": "Clean body paragraph B.", "similarity": 0.85},
                    ]
                },
            })
        if url.endswith("/documents"):
            return _FakeResp({"code": 0, "data": [{"id": "doc_new"}]})
        if url.endswith("/chunks"):
            return _FakeResp({"code": 0, "data": True})
        raise AssertionError(f"Unexpected POST {url}")

    def get(self, url: str, **kwargs):
        self.calls.append(("GET", url))
        return _FakeResp({
            "code": 0,
            "data": {"docs": [{"id": "d1", "meta_fields": {"title": "Systems Engineering", "author": "Alice Smith", "year": "2025"}}]},
        })

    def put(self, url: str, **kwargs):
        self.calls.append(("PUT", url))
        return _FakeResp({"code": 0, "data": True})


class TestRagflowEnriched(unittest.TestCase):
    def test_two_step_search_and_meta_cache(self) -> None:
        sess = _FakeSession()
        client = RagflowEnrichedClient(RagflowConfig("http://localhost", "fake-key", "ds-1"), session=sess)
        res = client.enriched_search("systems architecture", top_k=2)
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]["citation"], "[Systems Engineering | Alice Smith 2025]")
        self.assertTrue(res[0]["display"].startswith("[Systems Engineering | Alice Smith 2025] Clean body"))
        # Two chunks from same doc_id should trigger only ONE GET metadata query!
        get_calls = [c for c in sess.calls if c[0] == "GET"]
        self.assertEqual(len(get_calls), 1)

    def test_zero_pollution_ingest(self) -> None:
        sess = _FakeSession()
        client = RagflowEnrichedClient(RagflowConfig("http://localhost", "fake-key", "ds-1"), session=sess)
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "clean.txt"
            f.write_text("Pure content without header spam.", encoding="utf-8")
            out = client.upload_clean_document(f, meta_fields={"title": "Clean Doc", "author": "Bob", "year": "2026"})
            self.assertEqual(out["doc_id"], "doc_new")
            self.assertEqual([c[0] for c in sess.calls], ["POST", "PUT", "POST"])

    def test_citation_truncation(self) -> None:
        c = format_citation({"title": "Handbook", "author": "张三、李四、王五、赵六、钱七、孙八、周九", "year": "2024"})
        self.assertIn("et al.", c)


if __name__ == "__main__":
    unittest.main()
