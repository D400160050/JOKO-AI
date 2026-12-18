# Hai JOKO — recording guide

This guide prepares a small, private first dataset for the custom Indonesian wake phrase. It does not train or create an ONNX model.

## Before recording

- Record only your own voice or voices from people who clearly agree to contribute.
- Never record private conversations, bystanders, or background media.
- Keep audio files on your own PC. Do not commit WAV files to GitHub.
- Use pseudonymous speaker IDs such as `spk_001`; do not put real names in filenames or manifests.
- A speaker can ask to have their recordings removed before training.

## Recording target

Phrase: **"Hai JOKO"**, spoken naturally in Indonesian.

For a first prototype, aim for:
- 30–50 separate positive clips from the primary consenting speaker.
- If available, 10–20 clips from each additional consenting speaker.
- Separate clips with natural variations in pace, loudness, distance, and microphone orientation. Do not strain or shout.
- 2–5 seconds of ordinary non-target audio per negative clip, such as neutral sentences spoken by the same consenting contributors. Avoid private or copyrighted background recordings.

These are initial collection targets, not a guarantee of accuracy. A robust model will need substantially more varied data and a held-out test set.

## Audio format

The current validator expects:
- WAV, uncompressed PCM
- 16,000 Hz
- Mono
- 16-bit
- 0.25–8 seconds per clip

Keep positive and negative examples separate. Suggested layout:

```text
hai-joko-dataset/
  positive/
    spk_001/
      session_001/
        hj_001.wav
  negative/
    spk_001/
      session_001/
        neg_001.wav
  manifests/
```

## Validate

From the repository root:

```bash
python tools/validate_hai_joko_dataset.py ./hai-joko-dataset/positive
python tools/validate_hai_joko_dataset.py ./hai-joko-dataset/negative
```

A passing check verifies file format and basic signal quality only. A human must still listen to each clip and confirm the label. Do not train on mislabeled or unconsented clips.

## Dataset split

Keep entire speakers and recording sessions together when creating train, validation, and test splits. Never randomly split near-duplicate clips from one session across all three sets. Keep the final test set untouched until model selection is finished.

## Model gate

Do not create or bundle `hai_joko.onnx` until the training pipeline's tensor contract is confirmed against the Android runtime. Record model provenance, license, checksum, threshold, false activations per hour, missed detections, and device-test results. Do not substitute an English model or an empty placeholder.
