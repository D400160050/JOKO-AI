# Hai JOKO recording checklist (local-only)

This is the next data-collection step before training. It does **not** create or certify a model.

## What to record

The target phrase is exactly **"Hai JOKO"**, spoken naturally in Indonesian.

Start with a small pilot:
- 30–50 separate positive clips from the primary speaker.
- If available, 10–20 clips each from 2–3 additional speakers who explicitly agree to participate.
- 30–50 negative clips: ordinary Indonesian sentences that do not say the target phrase, plus a few similar-sounding near-miss phrases.
- Include a little quiet room ambience as negative audio. Do not record private conversations, bystanders, or media without permission.

Vary natural pace, distance, and phone orientation. Use one phrase per file. Do not force anyone to change their voice or continue if uncomfortable. The pilot is only for checking the recording workflow; it is not enough to claim reliable detection.

## Required file format

- WAV, uncompressed PCM
- 16,000 Hz
- Mono
- 16-bit
- Each clip 0.5–3 seconds is preferred for the first pilot

Keep each speaker and recording session in separate folders. Use pseudonymous folder names such as `speaker_a/session_01`; do not put real names in filenames or labels.

## Local folder layout

Create this folder on your own computer. Do not commit raw recordings to GitHub.

```text
hai-joko-dataset/
  positive/
    speaker_a/session_01/*.wav
    speaker_b/session_01/*.wav
  negative/
    speaker_a/session_01/*.wav
    speaker_b/session_01/*.wav
```

## Validate the recordings

From the repository root:

```bash
python tools/validate_wakeword_dataset.py "hai-joko-dataset/positive/**/*.wav"
python tools/validate_wakeword_dataset.py "hai-joko-dataset/negative/**/*.wav"
```

The validator checks audio format and basic signal level only. Listen to every clip and confirm its label manually. A format PASS does not mean the phrase was spoken correctly.

## Before training

1. Confirm consent for every contributor and remove any clip they withdraw.
2. Review all positive and negative labels manually.
3. Split by speaker and session into train, validation, and held-out test sets. Never put clips from the same session across splits.
4. Confirm the training recipe and ONNX tensor contract match the Android `openWakeWord-android` runtime.
5. Measure false activations per hour, missed detections, latency, and performance in ordinary background noise.
6. Keep the held-out test set untouched until final evaluation.

## Privacy

Raw audio stays on the contributor's device or private project storage. Do not upload voice recordings to a public GitHub repository or share them in chat. If you want help checking the pipeline, share only validator output and anonymized metadata first.
