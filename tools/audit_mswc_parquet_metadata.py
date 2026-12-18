#!/usr/bin/env python3
"""Count Indonesian MSWC keyword metadata without reading embedded audio columns.

Reads only keyword, speaker_id and is_valid Parquet columns from the canonical
MLCommons id_wav train/validation/test shards. User recordings are never used.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from collections import defaultdict

import fsspec
import pyarrow.parquet as pq

BASE = (
    "https://huggingface.co/datasets/MLCommons/ml_spoken_words/resolve/"
    "refs%2Fconvert%2Fparquet/id_wav/{split}/0000.parquet"
)
SPLITS = ("train", "validation", "test")
TARGETS = ("hai", "joko")
COLUMNS = ("keyword", "speaker_id", "is_valid")


def normalize(value: object) -> str:
    if value is None:
        return ""
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def audit_split(split: str) -> dict:
    url = BASE.format(split=split) + "?download=true"
    fs = fsspec.filesystem("https")
    # Random-access reads fetch the Parquet footer and selected column chunks.
    # The potentially large embedded audio column is never requested.
    with fs.open(url, "rb", block_size=8 * 1024 * 1024) as source:
        parquet = pq.ParquetFile(source)
        available = set(parquet.schema.names)
        missing = sorted(set(COLUMNS) - available)
        if missing:
            raise RuntimeError(f"{split}: required metadata columns missing: {missing}")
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
                if is_valid is True:
                    valid_rows += 1
                if word in TARGETS:
                    counts[word] += 1
                    if is_valid is True:
                        valid_counts[word] += 1
                    if speaker is not None and str(speaker).strip():
                        speakers[word].add(str(speaker).strip())
    return {
        "split": split,
        "rows_scanned": rows,
        "valid_rows": valid_rows,
        "targets": {
            word: {
                "all_rows": counts[word],
                "valid_rows": valid_counts[word],
                "unique_speakers": len(speakers[word]),
            }
            for word in TARGETS
        },
        "audio_column_read": False,
    }


def main() -> int:
    report = {
        "dataset": "MLCommons/ml_spoken_words",
        "config": "id_wav",
        "method": "canonical Parquet metadata column projection",
        "normalization": "Unicode NFKC + strip + casefold; exact equality",
        "columns_read": list(COLUMNS),
        "audio_column_read": False,
        "splits": [],
    }
    for split in SPLITS:
        report["splits"].append(audit_split(split))
    totals = {
        word: {
            "all_rows": sum(x["targets"][word]["all_rows"] for x in report["splits"]),
            "valid_rows": sum(x["targets"][word]["valid_rows"] for x in report["splits"]),
            "unique_speakers_across_splits": None,
        }
        for word in TARGETS
    }
    report["totals"] = totals
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)
