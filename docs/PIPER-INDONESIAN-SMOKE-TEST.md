# Piper Indonesian local smoke test — Hai JOKO

Purpose: check whether the available Indonesian Piper voice pronounces the exact call phrase naturally before any dataset-generation work.

## Important license note

The Hugging Face repository page labels the voice collection MIT, but the Indonesian model card in the piper-checkpoints dataset links the source dataset to CC BY-NC-SA 4.0. A different piper-voices model card points to a Kaggle dataset and says "See URL" for its license. These records do not establish a clean, unambiguous license for every upstream training-data component. Do not use this voice or generated audio in a distributed/commercial training corpus until the model and dataset provenance/license are clarified.

References:
- https://huggingface.co/rhasspy/piper-voices/tree/main/id/id_ID/news_tts/medium
- https://huggingface.co/datasets/rhasspy/piper-checkpoints/blob/main/id/id_ID/news_tts/medium/MODEL_CARD
- https://huggingface.co/rhasspy/piper-voices/blob/main/id/id_ID/news_tts/medium/MODEL_CARD

## Local-only procedure

1. On the user's own computer, obtain Piper and the Indonesian voice model only from sources the user has reviewed.
2. Keep the executable and model files local. Do not upload the user's own voice recording or generated audio to a third-party service.
3. Run the smoke-test script:

```powershell
py tools/piper_smoke_test.py --piper piper --model "C:\path\to\id_ID-news_tts-medium.onnx"
```

If Piper is not on PATH, pass the full path to its executable with --piper.

4. The script writes three WAV files to `hai-joko-tts-smoke`:
   - Hai JOKO.
   - Hai, JOKO.
   - Hai Joko!
5. Listen to the files and assess whether "Hai" and "JOKO" sound natural, distinct, and consistent. This is a human listening check; the script does not judge pronunciation automatically.

## Decision

- If pronunciation is poor or inconsistent: stop; do not generate thousands of samples.
- If pronunciation is acceptable: record the exact model/version/checksum and resolve model + source dataset licensing before any expanded use.
- This smoke test does not train a detector, validate wake-word accuracy, or create hai_joko.onnx.
- Do not commit the generated WAVs or model files to GitHub.
