#!/usr/bin/env python3
"""Generate a tiny LOCAL Piper Indonesian pronunciation smoke test.

This is only for listening/quality review. It does not create training data,
does not download models, and does not upload audio anywhere.
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--piper", default="piper", help="Piper executable path (default: piper on PATH)")
    parser.add_argument("--model", required=True, type=Path, help="local Indonesian Piper .onnx voice model")
    parser.add_argument("--output", type=Path, default=Path("hai-joko-tts-smoke"), help="local output folder")
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"model file not found: {args.model}")

    args.output.mkdir(parents=True, exist_ok=True)
    # Punctuation variants help check how the TTS engine handles the same call phrase.
    # The phrase itself remains Hai JOKO; these are not distinct wake-word labels.
    variants = [
        ("01", "Hai JOKO."),
        ("02", "Hai, JOKO."),
        ("03", "Hai Joko!"),
    ]

    for number, phrase in variants:
        target = args.output / f"hai_joko_{number}.wav"
        command = [
            args.piper,
            "--model", str(args.model.resolve()),
            "--output_file", str(target.resolve()),
        ]
        print(f"Generating {target} from text: {phrase!r}")
        try:
            subprocess.run(
                command,
                input=(phrase + "\n").encode("utf-8"),
                check=True,
            )
        except FileNotFoundError:
            parser.error(f"Piper executable not found: {args.piper}")
        except subprocess.CalledProcessError as exc:
            print(f"Piper failed for {target.name} with exit code {exc.returncode}")
            return exc.returncode or 1

        if not target.is_file() or target.stat().st_size == 0:
            print(f"ERROR: Piper did not create a valid output file: {target}")
            return 1

    print()
    print(f"Created {len(variants)} local WAV files in: {args.output.resolve()}")
    print("Listen to all three. Reject unnatural pronunciation or unclear JOKO.")
    print("These samples are a pronunciation smoke test, NOT a trained wake-word model.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
