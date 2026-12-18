# Local Indonesian TTS smoke test

This is the next small, reversible experiment for the "Hai JOKO" wake word.

## What it does

The script `tools/smoke_test_indonesian_tts.py` asks an already-installed local Piper CLI to speak five punctuation/capitalization variants of the exact target phrase. It writes WAVs to a local output folder and prints their audio properties. Listen to them manually; the script cannot judge pronunciation quality.

## What it does not do

- It does not download Piper, model weights, or audio.
- It does not upload or clone anyone's voice.
- It does not create 20,000 training samples.
- It does not train or export `hai_joko.onnx`.
- It does not certify the model, output audio, or source dataset licenses.

## Run locally

Prerequisites: a local Piper CLI executable, an Indonesian Piper ONNX voice model, and its matching JSON config sidecar. Keep those files and generated WAVs on your own computer.

```bash
python tools/smoke_test_indonesian_tts.py --model /path/to/indonesian_voice.onnx --output ./hai-joko-tts-smoke-test
```

If Piper is not on PATH:

```bash
python tools/smoke_test_indonesian_tts.py --piper /path/to/piper --model /path/to/indonesian_voice.onnx
```

## Manual review checklist

1. Listen to all five WAVs.
2. Confirm the output clearly says "Hai JOKO" (not "Joko" alone or a different pronunciation).
3. Reject robotic, clipped, silent, or inconsistent samples.
4. Record the exact voice model name, model version, model-card URL, model license, and training-dataset license separately.
5. Do not use generated audio for training until the intended distribution/use is permitted by every applicable license.

## License caution

A software repository license does not automatically license its voice weights or the dataset used to train those weights. Check the exact model card and source dataset terms. If a non-commercial dataset license applies, do not assume the resulting voice model or generated samples are suitable for commercial distribution. Ask for a rights review before bundling the voice or training data in a distributed app.
