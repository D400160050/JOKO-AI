# Hai JOKO local dataset validator

The repository includes `tools/validate_hai_joko_dataset.py`.

## Purpose

The script checks local WAV files for:
- Uncompressed PCM WAV
- 16 kHz sample rate
- Mono channel
- 16-bit samples
- Duration between 0.25 and 8 seconds
- Very low RMS and possible clipping
- Duplicate files by SHA-256

It does not upload audio, transcribe speech, verify the spoken phrase, verify consent, or train a model.

## Run locally

```bash
python tools/validate_hai_joko_dataset.py ./hai-joko-dataset/positive
python tools/validate_hai_joko_dataset.py ./hai-joko-dataset/negative
```

Use separate folders for positive wake-phrase samples and negative non-wake samples. Keep the owner's samples in a clearly labeled private subfolder and additional consenting speakers in separate pseudonymous folders.

## Privacy

Only use recordings from people who knowingly agreed to contribute. Do not record private conversations or bystanders. Keep raw recordings private and local; this script reads files in place and does not transmit them.

## Important limitation

A passing result confirms basic file properties only. A human must still confirm labels and phrase content. Model readiness requires speaker/session-separated train, validation, and held-out test sets, plus measured false activations and missed detections on the target phone.
