#!/usr/bin/env python3
"""Local Indonesian Chatterbox TTS smoke test for the Hai JOKO phrase.

Uses the published Indonesian fine-tune for text-only synthesis. It does not
use an audio prompt, clone a voice, upload user recordings, or train a model.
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
    args = parser.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA requested but PyTorch cannot see a CUDA GPU.")
    device = "cuda" if args.device == "cuda" or (
        args.device == "auto" and torch.cuda.is_available()
    ) else "cpu"

    args.output.mkdir(parents=True, exist_ok=True)
    print(f"Loading base Chatterbox model on {device}...")
    model = ChatterboxTTS.from_pretrained(device=device)

    print(f"Loading Indonesian fine-tune checkpoint from {MODEL_REPO}...")
    checkpoint_path = hf_hub_download(repo_id=MODEL_REPO, filename=CHECKPOINT)
    state = load_file(checkpoint_path, device="cpu")
    model.t3.load_state_dict(state)
    if device == "cuda":
        torch.cuda.empty_cache()

    for index, phrase in enumerate(PHRASES, start=1):
        print(f"[{index}/{len(PHRASES)}] Synthesizing: {phrase}")
        audio = model.generate(phrase)
        destination = args.output / f"hai_joko_{index:02d}.wav"
        ta.save(str(destination), audio.detach().cpu(), model.sr)
        print(f"Saved {destination} ({model.sr} Hz)")

    print("\nListen to every clip and verify the exact phrase and pronunciation.")
    print("Do not use outputs for training until model/data licensing and attribution are reviewed.")
    print("This is only a TTS pronunciation test; it does not train hai_joko.onnx.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
