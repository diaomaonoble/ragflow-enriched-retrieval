#!/usr/bin/env python3
"""CLI for RAGFlow Two-Step Enriched Retrieval and Zero-Pollution Ingestion."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .client import RagflowConfig, RagflowEnrichedClient


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="RAGFlow Two-Step Enriched Retrieval CLI")
    parser.add_argument("--env-file", default="", help="Optional .env file with RAGFLOW_BASE_URL/API_KEY/DATASET_ID")
    parser.add_argument("--dataset-id", default="", help="Override RAGFLOW_DATASET_ID")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_s = sub.add_parser("search", help="Run two-step enriched retrieval")
    p_s.add_argument("query", nargs="+")
    p_s.add_argument("--top-k", type=int, default=5)
    p_s.add_argument("--min-sim", type=float, default=0.0)
    p_s.add_argument("--json", action="store_true")

    p_u = sub.add_parser("ingest", help="Upload clean file + set document meta_fields + trigger parse")
    p_u.add_argument("file", help="Path to clean TXT/MD/PDF document")
    p_u.add_argument("--title", required=True)
    p_u.add_argument("--author", default="-")
    p_u.add_argument("--year", default="?")
    p_u.add_argument("--source", default="")
    p_u.add_argument("--no-parse", action="store_true")

    args = parser.parse_args()
    cfg = RagflowConfig.from_env(args.env_file or None)
    if args.dataset_id:
        cfg = RagflowConfig(base_url=cfg.base_url, api_key=cfg.api_key, dataset_id=args.dataset_id)
    client = RagflowEnrichedClient(cfg)

    if args.cmd == "search":
        res = client.enriched_search(" ".join(args.query), top_k=args.top_k, similarity_cutoff=args.min_sim)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            for idx, r in enumerate(res, 1):
                print(f"[{idx}] (sim={r['similarity']:.4f}) {r['citation']}")
                print(f"    {r['content'][:300]}\n")
        return 0

    if args.cmd == "ingest":
        meta = {"title": args.title, "author": args.author, "year": args.year}
        if args.source:
            meta["source"] = args.source
        out = client.upload_clean_document(Path(args.file), meta_fields=meta, trigger_parse=not args.no_parse)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
