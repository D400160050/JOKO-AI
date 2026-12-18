#!/usr/bin/env python3
"""Audit all published Indonesian MSWC Parquet shards using metadata columns only.

Discovers shards from the Hugging Face Dataset Viewer API. Never requests the
audio column and never reads the user's private recordings.
"""
from __future__ import annotations

import json
import sys
import time
import unicodedata
from collections import defaultdict
from urllib.parse import urlparse

import fsspec
import pyarrow.parquet as pq
import requests

DATASET = "MLCommons/ml_spoken_words"
CONFIG = "id_wav"
PARQUET_API = "https://datasets-server.huggingface.co/parquet"
SPLITS = ("train", "validation", "test")
TARGETS = ("hai", "joko")
COLUMNS = ("keyword", "speaker_id", "is_valid")


def normalize(value: object) -> str:
    if value is None:
        return ""
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def discover_shards() -> dict[str, list[dict]]:
    response = requests.get(PARQUET_API, params={"dataset": DATASET}, timeout=60)
    response.raise_for_status()
    payload = response.json()
    entries = payload.get("parquet_files")
    if not isinstance(entries, list):
        raise RuntimeError(f"Unexpected Dataset Viewer response keys: {sorted(payload)}")

    result = {split: [] for split in SPLITS}
    for entry in entries:
        if entry.get("config") != CONFIG:
            continue
        split = entry.get("split")
        url = entry.get("url")
        if split in result and isinstance(url, str) and url.startswith("https://"):
            result[split].append({
                "filename": entry.get("filename") or urlparse(url).path.rsplit("/", 1)[-1],
                "url": url,
                "size": entry.get("size"),
            })
    for split, shards in result.items():
        shards.sort(key=lambda item: item["filename"])
        if not shards:
            raise RuntimeError(
                f"No Parquet shards discovered for config={CONFIG}, split={split}. "
                "Refusing to report partial or misleading counts."
            )
    return result


def audit_shard(split: str, shard: dict) -> dict:
    fs = fsspec.filesystem("https")
    last_error = None
    for attempt in range(3):
        try:
            with fs.open(shard["url"], "rb", block_size=8 * 1024 * 1024) as source:
                parquet = pq.ParquetFile(source)
                available = set(parquet.schema.names)
                missing = sorted(set(COLUMNS) - available)
                if missing:
                    raise RuntimeError(f"Required metadata columns missing: {missing}")
                counts = defaultdict(int)
                valid_counts = defaultdict(int)
                speakers = defaultdict(set)
                rows = 0
                valid_rows = 0
                for batch in parquet.iter_batches(batch_size=65536, columns=list(COLUMNS)):
                    data = batch.to_pydict()
                    for keyword, speaker, is_valid in zip(
                        data["keyword"], data["speaker_id"], data["is_valid"]
                    ):
                        rows += 1
                        word = normalize(keyword)
                        valid = is_valid is True or str(is_valid).strip().casefold() == "true"
                        if valid:
                            valid_rows += 1
                        if word in TARGETS:
                            counts[word] += 1
                            if valid:
                                valid_counts[word] += 1
                            if speaker is not None and str(speaker).strip():
                                speakers[word].add(str(speaker).strip())
            return {
                "filename": shard["filename"],
                "rows_scanned": rows,
                "valid_rows": valid_rows,
                "targets": {
                    word: {
                        "all_rows": counts[word],
                        "valid_rows": valid_counts[word],
                        "unique_speakers": len(speakers[word]),
                    } for word in TARGETS
                },
                "speaker_ids": {word: sorted(speakers[word]) for word in TARGETS},
                "audio_column_read": False,
            }
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"{split}/{shard['filename']}: {last_error}") from last_error


def main() -> int:
    shards = discover_shards()
    report = {
        "dataset": DATASET,
        "config": CONFIG,
        "method": "Dataset Viewer shard discovery + Parquet metadata projection",
        "normalization": "Unicode NFKC + strip + casefold; exact equality",
        "columns_read": list(COLUMNS),
        "audio_column_read": False,
        "shard_discovery": "complete list returned by Dataset Viewer /parquet endpoint",
        "splits": [],
    }
    global_speakers = {word: set() for word in TARGETS}
    totals = {
        word: {"all_rows": 0, "valid_rows": 0}
        for word in TARGETS
    }

    for split in SPLITS:
        shard_reports = []
        split_speakers = {word: set() for word in TARGETS}
        split_totals = {word: {"all_rows": 0, "valid_rows": 0} for word in TARGETS}
        split_rows = 0
        for shard in shards[split]:
            item = audit_shard(split, shard)
            shard_reports.append(item)
            split_rows += item["rows_scanned"]
            for word in TARGETS:
                values = item["targets"][word]
                split_totals[word]["all_rows"] += values["all_rows"]
                split_totals[word]["valid_rows"] += values["valid_rows"]
                split_speakers[word].update(item["speaker_ids"][word])
                global_speakers[word].update(item["speaker_ids"][word])
        for word in TARGETS:
            totals[word]["all_rows"] += split_totals[word]["all_rows"]
            totals[word]["valid_rows"] += split_totals[word]["valid_rows"]
        report["splits"].append({
            "split": split,
            "shard_count": len(shard_reports),
            "rows_scanned": split_rows,
            "targets": {
                word: {
                    **split_totals[word],
                    "unique_speakers": len(split_speakers[word]),
                } for word in TARGETS
            },
            "shards": shard_reports,
        })

    report["totals"] = {
        word: {
            **totals[word],
            "unique_speakers_across_splits": len(global_speakers[word]),
        } for word in TARGETS
    }
    report["complete"] = True
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"complete": False, "error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        raise SystemExit(1)
