#!/usr/bin/env python3
"""Build a reviewable negative manifest from a Common Voice-style TSV.

This does not download audio, inspect waveform content, or certify labels.
Every selected transcript must be reviewed before use.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

# Normalize punctuation/spacing before checking obvious target spellings.
TARGET = re.compile(r"\b(?:hai|hey)\s+j[o0]k[o0]\b", re.IGNORECASE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tsv", type=Path, help="validated.tsv from the selected release")
    parser.add_argument("--clips-dir", type=Path, required=True,
                        help="directory containing extracted clips")
    parser.add_argument("--out", type=Path, default=Path("negative_manifest_review.csv"))
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()

    if not args.tsv.is_file():
        parser.error(f"TSV not found: {args.tsv}")
    if not args.clips_dir.is_dir():
        parser.error(f"clips directory not found: {args.clips_dir}")
    if args.limit < 1:
        parser.error("--limit must be positive")

    root = args.clips_dir.resolve()
    rows: list[dict[str, str]] = []
    missing = unsafe = 0

    with args.tsv.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if not reader.fieldnames or not {"path", "sentence"}.issubset(reader.fieldnames):
            parser.error("TSV must contain 'path' and 'sentence' columns")

        for row in reader:
            sentence = (row.get("sentence") or "").strip()
            clip_name = (row.get("path") or "").strip()
            if not sentence or not clip_name:
                continue

            # Catch punctuation-separated and repeated whitespace variants.
            normalized = re.sub(r"[^\w]+", " ", sentence, flags=re.UNICODE).casefold()
            normalized = " ".join(normalized.split())
            if TARGET.search(normalized):
                continue

            clip_path = (root / clip_name).resolve()
            if clip_path != root and root not in clip_path.parents:
                unsafe += 1
                continue
            if not clip_path.is_file():
                missing += 1
                continue

            rows.append({
                "clip_path": str(clip_path),
                "transcript": sentence,
                "label": "negative_candidate",
                "review_status": "manual_review_required",
                "source": "Mozilla Common Voice; verify exact release/license",
            })
            if len(rows) >= args.limit:
                break

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["clip_path", "transcript", "label", "review_status", "source"]
    with args.out.open("w", encoding="utf-8", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} candidate row(s) to {args.out}")
    print(f"Missing clip files skipped: {missing}")
    print(f"Unsafe paths skipped: {unsafe}")
    print("Manual transcript and audio review is mandatory; candidates are not approved negatives.")
    print("This script does not download, copy, upload, or modify audio files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
