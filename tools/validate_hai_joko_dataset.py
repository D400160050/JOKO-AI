#!/usr/bin/env python3
"""Validate local Hai JOKO WAV dataset files.

This checks file format and basic signal quality only. It does not verify
spoken content, speaker consent, labels, or wake-word accuracy. No audio is
uploaded or copied by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import wave
from pathlib import Path


def inspect(path: Path) -> tuple[bool, str, str]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        with wave.open(str(path), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            rate = wav.getframerate()
            frames = wav.getnframes()
            compression = wav.getcomptype()
            duration = frames / rate if rate else 0
            raw = wav.readframes(frames)
    except (wave.Error, EOFError) as exc:
        return False, f"not a readable PCM WAV: {exc}", digest

    problems = []
    if channels != 1:
        problems.append(f"expected mono, got {channels} channels")
    if width != 2:
        problems.append(f"expected 16-bit PCM, got {width * 8}-bit")
    if rate != 16000:
        problems.append(f"expected 16000 Hz, got {rate} Hz")
    if compression != "NONE":
        problems.append(f"expected uncompressed PCM, got {compression}")
    if not 0.25 <= duration <= 8.0:
        problems.append(f"duration {duration:.2f}s outside 0.25-8.0s")

    if width == 2 and raw:
        sample_count = len(raw) // 2
        # Signed little-endian 16-bit PCM.
        samples = [int.from_bytes(raw[i:i + 2], "little", signed=True)
                   for i in range(0, len(raw) - 1, 2)]
        if samples:
            rms = math.sqrt(sum(s * s for s in samples) / len(samples))
            peak = max(abs(s) for s in samples)
            clipped = sum(1 for s in samples if abs(s) >= 32760) / len(samples)
            if rms < 80:
                problems.append("very low RMS; check for silence or very weak audio")
            if clipped > 0.01:
                problems.append(f"possible clipping: {clipped * 100:.2f}% samples near full scale")

    message = "; ".join(problems) if problems else "format checks passed"
    return not problems, message, digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="folder containing WAV files")
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error(f"not a directory: {args.directory}")

    files = sorted(p for p in args.directory.rglob("*")
                   if p.is_file() and p.suffix.lower() == ".wav")
    if not files:
        print("No WAV files found.")
        return 1

    seen: dict[str, Path] = {}
    failures = 0
    for path in files:
        ok, message, digest = inspect(path)
        duplicate = f"; duplicate of {seen[digest]}" if digest in seen else ""
        seen.setdefault(digest, path)
        print(f"{'OK' if ok else 'CHECK'}  {path}: {message}{duplicate}")
        if not ok:
            failures += 1

    print(f"\nChecked {len(files)} file(s); {failures} file(s) need attention.")
    print("A passing result checks only WAV format/basic signal quality, not phrase correctness or model readiness.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
