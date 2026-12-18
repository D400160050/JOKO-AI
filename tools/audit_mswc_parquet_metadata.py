#!/usr/bin/env python3
"""Discover and audit Indonesian MSWC Parquet shards via the Hugging Face Hub tree API.

Only keyword, speaker_id and is_valid columns are read. The audio column and
all private user recordings are excluded.
"""
from __future__ import annotations

import json
import sys
import time
import unicodedata
from collections import defaultdict
from urllib.parse import quote

import fsspec
import pyarrow.parquet as pq
import requests

DATASET = "MLCommons/ml_spoken_words"
BRANCH = "refs/convert/parquet"
CONFIG = "id_wav"
SPLITS = ("train", "validation", "test")
TARGETS = ("hai", "joko")
COLUMNS = ("keyword", "speaker_id", "is_valid")
API = f"https://huggingface.co/api/datasets/{DATASET}/tree/{quote(BRANCH, safe='')}/{CONFIG}"


def normalize(value):
    if value is None:
        return ""
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def discover():
    session = requests.Session()
    found = {s: [] for s in SPLITS}
    params = {"recursive": "true", "expand": "false", "limit": "1000"}
    url = API
    while url:
        response = session.get(url, params=params if url == API else None, timeout=60)
        response.raise_for_status()
        page = response.json()
        if not isinstance(page, list):
            raise RuntimeError("Unexpected Hugging Face Hub tree response")
        for item in page:
            path = item.get("path", "")
            if not path.endswith(".parquet"):
                continue
            for split in SPLITS:
                prefix = f"{CONFIG}/{split}/"
                if path.startswith(prefix):
                    found[split].append({
                        "path": path,
                        "size": item.get("size"),
                        "url": f"https://huggingface.co/datasets/{DATASET}/resolve/{quote(BRANCH, safe='')}/{quote(path, safe='/')}"
                    })
        link = response.links.get("next", {}).get("url")
        url = link
    for split, files in found.items():
        files.sort(key=lambda x: x["path"])
        if not files:
            raise RuntimeError(f"No parquet files found for {CONFIG}/{split}; no partial totals reported")
    return found


def audit_file(split, item):
    fs = fsspec.filesystem("https")
    last = None
    for attempt in range(3):
        try:
            with fs.open(item["url"], "rb", block_size=8 * 1024 * 1024) as src:
                pf = pq.ParquetFile(src)
                missing = sorted(set(COLUMNS) - set(pf.schema.names))
                if missing:
                    raise RuntimeError(f"Missing metadata columns: {missing}")
                counts = defaultdict(int)
                valid_counts = defaultdict(int)
                speaker_sets = defaultdict(set)
                rows = valid_rows = 0
                for batch in pf.iter_batches(batch_size=65536, columns=list(COLUMNS)):
                    d = batch.to_pydict()
                    for word_raw, speaker, valid_raw in zip(d["keyword"], d["speaker_id"], d["is_valid"]):
                        rows += 1
                        word = normalize(word_raw)
                        valid = valid_raw is True or str(valid_raw).strip().casefold() == "true"
                        valid_rows += int(valid)
                        if word in TARGETS:
                            counts[word] += 1
                            valid_counts[word] += int(valid)
                            if speaker is not None and str(speaker).strip():
                                speaker_sets[word].add(str(speaker).strip())
            return {
                "path": item["path"], "rows": rows, "valid_rows": valid_rows,
                "counts": {w: {"all": counts[w], "valid": valid_counts[w],
                               "speakers": sorted(speaker_sets[w])} for w in TARGETS},
                "audio_column_read": False
            }
        except Exception as exc:
            last = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"{split}/{item['path']}: {last}") from last


def main():
    files = discover()
    report = {"dataset": DATASET, "config": CONFIG, "discovery": "Hugging Face Hub repository tree",
              "columns_read": list(COLUMNS), "audio_column_read": False, "complete": False,
              "splits": []}
    grand = {w: {"all": 0, "valid": 0, "speakers": set()} for w in TARGETS}
    for split in SPLITS:
        file_results = [audit_file(split, item) for item in files[split]]
        split_totals = {w: {"all": 0, "valid": 0, "speakers": set()} for w in TARGETS}
        rows = 0
        for result in file_results:
            rows += result["rows"]
            for w in TARGETS:
                c = result["counts"][w]
                split_totals[w]["all"] += c["all"]
                split_totals[w]["valid"] += c["valid"]
                split_totals[w]["speakers"].update(c["speakers"])
                grand[w]["all"] += c["all"]
                grand[w]["valid"] += c["valid"]
                grand[w]["speakers"].update(c["speakers"])
        report["splits"].append({
            "split": split, "shard_count": len(file_results), "rows_scanned": rows,
            "targets": {w: {"all_rows": split_totals[w]["all"],
                            "valid_rows": split_totals[w]["valid"],
                            "unique_speakers": len(split_totals[w]["speakers"])} for w in TARGETS},
            "files": [{k: v for k, v in r.items() if k != "counts"} |
                      {"targets": {w: {a: b for a, b in r["counts"][w].items() if a != "speakers"}
                                   | {"unique_speakers": len(r["counts"][w]["speakers"])}
                                   for w in TARGETS}} for r in file_results]
        })
    report["totals"] = {w: {"all_rows": grand[w]["all"], "valid_rows": grand[w]["valid"],
                            "unique_speakers_across_splits": len(grand[w]["speakers"])} for w in TARGETS}
    report["complete"] = True
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"complete": False, "error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        raise SystemExit(1)
