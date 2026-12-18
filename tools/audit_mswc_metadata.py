#!/usr/bin/env python3
"""Count Indonesian MSWC keyword metadata from local Parquet files.

This tool deliberately reads only metadata columns. It never selects, decodes,
exports, or writes the audio column. It does not download the dataset.

Usage:
  python audit_mswc_metadata.py /path/to/indonesia_parquet_dir

Install:
  python -m pip install pyarrow

The input must be Parquet shards for the Indonesian MSWC split(s), with columns
named keyword, speaker_id, and optionally is_valid. Keep the original split
names in the filenames (for example train-000.parquet).
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

try:
    import pyarrow.parquet as pq
except ImportError as exc:
    raise SystemExit("Install dependency first: python -m pip install pyarrow") from exc

TARGETS = {"hai", "joko"}
REQUIRED = {"keyword", "speaker_id"}


def normalize(value: object) -> str:
    if value is None:
        return ""
    return unicodedata.normalize("NFKC", str(value)).strip().casefold()


def split_name(path: Path) -> str:
    name = path.stem.casefold()
    for split in ("train", "validation", "valid", "test"):
        if re.search(rf"(^|[-_.]){split}([-_.]|$)", name):
            return "validation" if split == "valid" else split
    return "unspecified"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()

    files = sorted(args.directory.rglob("*.parquet"))
    if not files:
        raise SystemExit("No local .parquet files found. This tool does not download data.")

    totals = defaultdict(lambda: {
        "rows": 0, "valid": 0, "invalid": 0, "speakers": set()
    })
    processed = 0

    for path in files:
        pf = pq.ParquetFile(path)
        available = set(pf.schema_arrow.names)
        missing = REQUIRED - available
        if missing:
            raise SystemExit(f"{path}: missing required metadata columns: {sorted(missing)}")
        columns = ["keyword", "speaker_id"]
        if "is_valid" in available:
            columns.append("is_valid")

        # Column projection: audio is intentionally never read.
        table = pf.read(columns=columns)
        split = split_name(path)
        for row in table.to_pylist():
            word = normalize(row.get("keyword"))
            if word not in TARGETS:
                continue
            item = totals[(split, word)]
            item["rows"] += 1
            speaker = row.get("speaker_id")
            if speaker is not None:
                item["speakers"].add(str(speaker))
            if "is_valid" not in row or row["is_valid"] is None or bool(row["is_valid"]):
                item["valid"] += 1
            else:
                item["invalid"] += 1
        processed += 1

    report = {
        "files_scanned": processed,
        "audio_column_read": False,
        "counts": [
            {
                "split": split,
                "keyword": word,
                "rows": data["rows"],
                "valid": data["valid"],
                "invalid": data["invalid"],
                "unique_speakers": len(data["speakers"]),
            }
            for (split, word), data in sorted(totals.items())
        ],
        "note": "Counts are only as complete as the supplied Indonesian Parquet shards.",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
