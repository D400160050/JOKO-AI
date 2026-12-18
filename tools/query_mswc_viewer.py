#!/usr/bin/env python3
"""Query public Hugging Face Dataset Viewer for exact Indonesian MSWC word counts.

This uses the Dataset Viewer /splits and /filter endpoints. It does not download
Parquet shards or audio archives and never requests the user's personal audio.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request

BASE = "https://datasets-server.huggingface.co"
DATASET = "MLCommons/ml_spoken_words"
TARGETS = ("hai", "joko")


def get_json(endpoint: str, params: dict[str, str]) -> dict:
    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "JOKO-AI-MSWC-metadata-audit/1.0"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.load(response)


def main() -> int:
    split_info = get_json("splits", {"dataset": DATASET})
    splits = split_info.get("splits", [])
    configs = sorted({x.get("config") for x in splits if x.get("config")})
    id_configs = [c for c in configs if c.lower() in ("id_wav", "id") or c.lower().startswith("id_wav_")]
    if not id_configs:
        print(json.dumps({"dataset": DATASET, "available_configs": configs, "error": "No Indonesian id_wav config found in Dataset Viewer."}, indent=2))
        return 2

    config = id_configs[0]
    available_splits = sorted({x.get("split") for x in splits if x.get("config") == config and x.get("split")})
    report = {"dataset": DATASET, "config": config, "counts": [], "note": "Counts from Dataset Viewer filter totals; no Parquet shards or audio archives downloaded."}

    for split in available_splits:
        for word in TARGETS:
            predicate = f'"keyword" = \'{word}\''
            result = get_json("filter", {
                "dataset": DATASET,
                "config": config,
                "split": split,
                "where": predicate,
                "offset": "0",
                "length": "1",
            })
            report["counts"].append({
                "split": split,
                "keyword": word,
                "count": result.get("num_rows_total"),
                "partial": result.get("partial", False),
            })

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)
