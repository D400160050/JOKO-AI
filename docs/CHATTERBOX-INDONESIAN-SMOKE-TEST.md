# Chatterbox Indonesian TTS smoke test — Hai JOKO

## Purpose

A local pronunciation test using the Indonesian fine-tune published as grandhigh/Chatterbox-TTS-Indonesian. It generates five short text-only phrase variants so the project owner can listen and judge whether "Hai JOKO" is spoken naturally.

The checkpoint is pinned to the reviewed Hugging Face revision 15027c1 by default. Initial model/checkpoint download requires internet access; inference can run locally after caching.

## Requirements

- Python 3.11+
- NVIDIA GPU with CUDA recommended; CPU mode is available but may be slow
- PyTorch / torchaudio build compatible with the installed CUDA version
- Packages: chatterbox-tts, huggingface_hub, safetensors
- Hugging Face access to the model repository

Install packages in a dedicated virtual environment. The model card documents a compatibility fallback using chatterbox-tts==0.1.1, ml_dtypes, transformers==4.44.2 and peft==0.11.1; use the model card's current instructions if dependency resolution differs.

## Run

```bash
python tools/smoke_test_chatterbox_indonesian.py --device auto
```

Force CUDA or CPU:

```bash
python tools/smoke_test_chatterbox_indonesian.py --device cuda
python tools/smoke_test_chatterbox_indonesian.py --device cpu
```

The script uses the model's text-only generation path. It intentionally does not accept an audio prompt and does not use voice cloning. The model revision can be overridden with `--revision`, but keep the reviewed default for reproducibility.

## Manual review

Listen to all five WAVs. Confirm:
- It clearly says "Hai JOKO".
- "JOKO" is pronounced consistently as intended.
- The phrase is not clipped, silent, or preceded by unrelated speech.
- The model does not add words or alter the target phrase.

Record the exact model revision, downloaded checkpoint checksum, output sample rate and test result locally. Do not commit generated WAVs.

## License and provenance gate

The model card declares Apache 2.0 for the fine-tuned model. Its dataset card describes a composite dataset whose component sources retain their respective licenses and attribution conditions: Espeak-ID-5K (MIT), FLEURS (CC BY 4.0; attribution to Google), and ind_famal (Apache 2.0). Preserve the applicable notices and attributions. Verify the pinned revision and upstream terms before redistributing generated data or relying on it in a distributed product.

## Important

This test only generates a few pronunciation samples. It does not generate a large training corpus, extract openWakeWord features, train a wake-word classifier, export ONNX, or validate Android runtime compatibility.
