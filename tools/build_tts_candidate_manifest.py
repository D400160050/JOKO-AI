#!/usr/bin/env python3
"""Create a review-only manifest for locally generated Hai JOKO TTS WAVs.

No audio is copied, modified, uploaded, or automatically approved.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import wave
from pathlib import Path

FIELDS = [
    "relative_path", "label", "speaker_id", "session_id", "transcript",
    "consent_confirmed", "split", "review_status", "source_model",
    "source_revision", "sha256", "sample_rate", "channels", "sample_width_bits",
    "duration_seconds",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_dir", type=Path, help="folder containing generated WAV files")
    parser.add_argument("--out", type=Path, default=Path("tts_candidates_review.csv"))
    parser.add_argument("--phrase", default="Hai JOKO.")
    parser.add_argument("--model", default="grandhigh/Chatterbox-TTS-Indonesian")
    parser.add_argument("--revision", default="15027c1")
    args = parser.parse_args()

    root = args.audio_dir.resolve()
    if not root.is_dir():
        parser.error(f"audio directory not found: {root}")
    files = sorted(p for p in root.glob("*.wav") if p.is_file())
    if not files:
        parser.error("no WAV files found directly inside the audio directory")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in files:
        try:
            with wave.open(str(path), "rb") as wav:
                channels = wav.getnchannels()
                rate = wav.getframerate()
                width = wav.getsampwidth()
                frames = wav.getnframes()
                duration = frames / rate if rate else 0
                compression = wav.getcomptype()
        except (wave.Error, EOFError) as error:
            print(f"SKIP {path.name}: unreadable WAV ({error})")
            continue

        if compression != "NONE":
            print(f"SKIP {path.name}: WAV is compressed")
            continue

        rows.append({
            "relative_path": path.relative_to(root).as_posix(),
            "label": "positive_candidate",
            "speaker_id": "synthetic_chatterbox",
            "session_id": "tts_smoke_test",
            "transcript": args.phrase,
            "consent_confirmed": "not_applicable_synthetic",
            "split": "pending",
            "review_status": "manual_listening_required",
            "source_model": args.model,
            "source_revision": args.revision,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "sample_rate": rate,
            "channels": channels,
            "sample_width_bits": width * 8,
            "duration_seconds": f"{duration:.3f}",
        })

    with args.out.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} review candidate(s) to {args.out}")
    print("All rows remain pending; listen to each file and verify its exact spoken content.")
    print("This manifest is not a training approval or a wake-word accuracy result.")
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
