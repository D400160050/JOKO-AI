#!/usr/bin/env python3
"""Metadata-only exact-word audit for Indonesian MSWC.

Reads only keyword, speaker_id, and is_valid Parquet columns using DuckDB
projection pushdown. Audio payloads are never selected or exported.
"""
import json
import sys

try:
    import duckdb
except ImportError:
    print("Missing dependency: pip install duckdb", file=sys.stderr)
    raise

BASE = (
    "https://huggingface.co/datasets/MLCommons/ml_spoken_words/resolve/"
    "refs%2Fconvert%2Fparquet/id_wav/{split}/0000.parquet?download=true"
)
TARGETS = {"hai", "joko"}
SPLITS = ("train", "validation", "test")


def sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def main():
    con = duckdb.connect(":memory:")
    con.execute("INSTALL httpfs")
    con.execute("LOAD httpfs")
    con.execute("SET enable_progress_bar = false")
    report = {
        "dataset": "MLCommons/ml_spoken_words",
        "language": "Indonesian (id)",
        "audit": "exact normalized keyword metadata only; audio column not selected",
        "targets": {},
        "splits": {},
    }
    for target in TARGETS:
        report["targets"][target] = {
            split: {"total": 0, "valid": 0, "invalid": 0, "unique_speakers": 0}
            for split in SPLITS
        }

    for split in SPLITS:
        url = BASE.format(split=split)
        query = f"""
            SELECT lower(trim(keyword)) AS normalized_keyword,
                   speaker_id,
                   is_valid
            FROM read_parquet({sql_quote(url)})
            WHERE lower(trim(keyword)) IN ('hai', 'joko')
        """
        rows = con.execute(query).fetchall()
        split_report = {}
        for target in TARGETS:
            matched = [row for row in rows if row[0] == target]
            valid_speakers = {row[1] for row in matched if row[2] and row[1]}
            valid_count = sum(1 for row in matched if row[2])
            invalid_count = len(matched) - valid_count
            values = {
                "total": len(matched),
                "valid": valid_count,
                "invalid": invalid_count,
                "unique_speakers": len(valid_speakers),
            }
            report["targets"][target][split] = values
            split_report[target] = values
        report["splits"][split] = split_report

    report["totals"] = {}
    for target in TARGETS:
        report["totals"][target] = {
            key: sum(report["targets"][target][split][key] for split in SPLITS)
            for key in ("total", "valid", "invalid")
        }
        report["totals"][target]["unique_speakers_across_splits"] = None
        # Speaker IDs are deliberately not retained or printed.
    print(json.dumps(report, ensure_ascii=False, indent=2))
    con.close()


if __name__ == "__main__":
    main()
