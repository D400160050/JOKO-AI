#!/usr/bin/env python3
"""Local Indonesian Chatterbox TTS smoke test for the Hai JOKO phrase.

Uses text-only synthesis. No audio prompt, voice cloning, user-audio upload,
or wake-word training is performed.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file

MODEL_REPO = "grandhigh/Chatterbox-TTS-Indonesian"
# Pin the published model revision used during this project's review.
MODEL_REVISION = "15027c1"
CHECKPOINT = "t3_cfg.safetensors"
PHRASES = [
    "Hai JOKO.",
    "Hai, Joko.",
    "Hai Joko!",
    "Hai... JOKO.",
    "Hai JOKO, dengarkan saya.",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("hai-joko-chatterbox-smoke-test"))
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--revision", default=MODEL_REVISION, help="Hugging Face model revision")
    args = parser.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA requested but PyTorch cannot see a CUDA GPU.")
    device = "cuda" if args.device == "cuda" or (
        args.device == "auto" and torch.cuda.is_available()
    ) else "cpu"

    args.output.mkdir(parents=True, exist_ok=True)
    print(f"Loading base Chatterbox model on {device}...")
    try:
        model = ChatterboxTTS.from_pretrained(device=device)
        print(f"Loading Indonesian fine-tune: {MODEL_REPO}@{args.revision}")
        checkpoint_path = hf_hub_download(
            repo_id=MODEL_REPO,
            filename=CHECKPOINT,
            revision=args.revision,
        )
        state = load_file(checkpoint_path, device="cpu")
        model.t3.load_state_dict(state)
    except torch.cuda.OutOfMemoryError:
        print(
            "CUDA ran out of memory. Close GPU-heavy apps and retry with --device cpu, "
            "or use a machine with more available VRAM."
        )
        return 3
    except Exception as error:
        print(f"Model setup failed: {type(error).__name__}: {error}")
        print("Check the Chatterbox installation, model access, and pinned revision.")
        return 2

    if device == "cuda":
        torch.cuda.empty_cache()

    failures = 0
    for index, phrase in enumerate(PHRASES, start=1):
        print(f"[{index}/{len(PHRASES)}] Synthesizing: {phrase}")
        destination = args.output / f"hai_joko_{index:02d}.wav"
        try:
            audio = model.generate(phrase)
            ta.save(str(destination), audio.detach().cpu(), model.sr)
            print(f"Saved {destination} ({model.sr} Hz)")
        except torch.cuda.OutOfMemoryError:
            print("CUDA ran out of memory during synthesis. Retry with --device cpu.")
            return 3
        except Exception as error:
            failures += 1
            print(f"Failed {destination.name}: {type(error).__name__}: {error}")

    print("\nListen to every successful clip and verify exact pronunciation.")
    print("Do not use outputs for training until model/data licensing and attribution are reviewed.")
    print("This is only a TTS pronunciation test; it does not train hai_joko.onnx.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
