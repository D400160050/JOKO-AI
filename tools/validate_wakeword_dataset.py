#!/usr/bin/env python3
"""Validate local Hai JOKO training WAVs without uploading or modifying audio.

Expected input: 16 kHz, mono, 16-bit PCM WAV. This is an intake/quality check,
not a model trainer and not proof that a wake-word model is accurate.
"""
from __future__ import annotations
import argparse
import glob
import math
import os
import wave
from array import array

TARGET_RATE = 16000
MIN_SECONDS = 0.5
MAX_SECONDS = 3.0


def inspect(path: str) -> tuple[bool, list[str], dict[str, float | int | str]]:
    problems: list[str] = []
    try:
        with wave.open(path, "rb") as wav:
            channels = wav.getnchannels()
            rate = wav.getframerate()
            width = wav.getsampwidth()
            frames = wav.getnframes()
            compression = wav.getcomptype()
            raw = wav.readframes(frames)
    except (wave.Error, OSError) as exc:
        return False, [f"cannot read WAV: {exc}"], {"file": os.path.basename(path)}

    duration = frames / rate if rate else 0.0
    if compression != "NONE":
        problems.append("WAV must use uncompressed PCM")
    if channels != 1:
        problems.append(f"expected mono, got {channels} channels")
    if rate != TARGET_RATE:
        problems.append(f"expected {TARGET_RATE} Hz, got {rate} Hz")
    if width != 2:
        problems.append(f"expected 16-bit PCM, got {width * 8}-bit")
    if not MIN_SECONDS <= duration <= MAX_SECONDS:
        problems.append(f"clip duration {duration:.2f}s outside {MIN_SECONDS:.1f}-{MAX_SECONDS:.1f}s")

    peak = rms = clipped_pct = 0.0
    if width == 2 and raw:
        samples = array("h")
        samples.frombytes(raw)
        # WAV PCM is little-endian; convert on big-endian hosts.
        if os.sys.byteorder != "little":
            samples.byteswap()
        count = len(samples)
        peak = max((abs(x) for x in samples), default=0)
        rms = math.sqrt(sum(x * x for x in samples) / count) if count else 0.0
        clipped_pct = 100.0 * sum(abs(x) >= 32760 for x in samples) / count if count else 0.0
        if peak == 0 or rms < 100:
            problems.append("audio appears silent or extremely quiet")
        if clipped_pct > 0.1:
            problems.append(f"possible clipping ({clipped_pct:.2f}% samples near full scale)")

    metrics = {
        "file": os.path.basename(path),
        "seconds": round(duration, 2),
        "sample_rate": rate,
        "channels": channels,
        "bits": width * 8,
        "peak": int(peak),
        "rms": round(rms, 1),
        "clipped_pct": round(clipped_pct, 3),
    }
    return not problems, problems, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="WAV paths or glob patterns")
    args = parser.parse_args()
    paths: list[str] = []
    for pattern in args.files:
        matches = glob.glob(pattern)
        paths.extend(matches if matches else [pattern])
    paths = sorted(set(paths))
    if not paths:
        print("No WAV files found.")
        return 2

    failures = 0
    for path in paths:
        ok, problems, metrics = inspect(path)
        status = "PASS" if ok else "CHECK"
        print(f"{status}: {metrics}")
        for problem in problems:
            print(f"  - {problem}")
        failures += not ok

    print(f"\nChecked {len(paths)} file(s); {failures} need attention.")
    print("A PASS only means the file meets basic format/level checks; it does not validate phrase labels or model quality.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
