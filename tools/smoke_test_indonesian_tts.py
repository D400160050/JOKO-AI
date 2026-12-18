#!/usr/bin/env python3
"""Generate a small local Piper TTS pronunciation smoke test for 'Hai JOKO'.

No network access, voice cloning, or user-audio upload is performed.
The Piper executable and model must already exist on the local computer.
This is a pronunciation check, not a training-data generator.
"""
from __future__ import annotations

import argparse
import subprocess
import wave
from pathlib import Path

PHRASES = [
    "Hai JOKO.",
    "Hai, Joko.",
    "Hai Joko!",
    "Hai... JOKO.",
    "Hai JOKO",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--piper", default="piper", help="Piper CLI executable or full path")
    parser.add_argument("--model", required=True, type=Path, help="Local Indonesian Piper .onnx model")
    parser.add_argument("--output", type=Path, default=Path("hai-joko-tts-smoke-test"))
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"model file not found: {args.model}")
    config = Path(str(args.model) + ".json")
    if not config.is_file():
        parser.error(f"model config not found: {config}")

    args.output.mkdir(parents=True, exist_ok=True)
    failures = 0
    for index, phrase in enumerate(PHRASES, start=1):
        destination = args.output / f"hai_joko_{index:02d}.wav"
        command = [
            args.piper,
            "--model", str(args.model),
            "--output_file", str(destination),
        ]
        try:
            result = subprocess.run(
                command, input=phrase + "\n", text=True,
                capture_output=True, check=False,
            )
        except FileNotFoundError:
            parser.error(f"Piper executable not found: {args.piper}")

        if result.returncode != 0 or not destination.is_file():
            failures += 1
            print(f"FAIL {destination.name}: {result.stderr.strip() or 'no WAV output'}")
            continue

        try:
            with wave.open(str(destination), "rb") as wav:
                duration = wav.getnframes() / wav.getframerate()
                print(
                    f"OK   {destination} | {wav.getframerate()} Hz | "
                    f"{wav.getnchannels()} ch | {wav.getsampwidth() * 8}-bit | "
                    f"{duration:.2f}s | text={phrase!r}"
                )
        except (wave.Error, EOFError) as error:
            failures += 1
            print(f"CHECK {destination}: output is not a readable WAV: {error}")

    print()
    print("Listen to every file and confirm the voice naturally says the exact phrase 'Hai JOKO'.")
    print("Do not use these clips for model training until the voice/model and source-data licenses are reviewed.")
    print("This smoke test does not measure wake-word accuracy or prove Indonesian training-pipeline compatibility.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
