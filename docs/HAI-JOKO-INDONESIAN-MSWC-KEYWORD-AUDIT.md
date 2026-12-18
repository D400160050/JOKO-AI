# Hai JOKO — Indonesian MSWC keyword-count audit

Status: metadata source verified; exact target-word counts are still unknown.

## What we can now verify

The Hugging Face SEACrowd mirror exposes an Indonesian MSWC configuration with:
- ISO-639-3 code `ind` mapped to the MLCommons language code `id`
- WAV and Opus variants
- train, validation, and test splits
- metadata fields: `file`, `is_valid`, `speaker_id`, `gender`, `keyword`, and audio
- CC-BY-4.0 license

The dataset loader builds its Parquet source from the MLCommons dataset and keeps the keyword and speaker metadata. This gives us a concrete route to count exact word coverage without guessing from the total 11-hour language size.

Sources:
- SEACrowd dataset card: https://huggingface.co/datasets/SEACrowd/mswc
- SEACrowd dataset loader: https://huggingface.co/datasets/SEACrowd/mswc/blob/main/mswc.py
- MLCommons dataset card: https://huggingface.co/datasets/MLCommons/ml_spoken_words

## Exact count status

| Target | Indonesian coverage | Count by split |
|---|---|---|
| `hai` | Not yet queried | Unknown |
| `joko` | Not yet queried | Unknown |

Do not infer that either word exists merely because the Indonesian language subset exists.

## Safe audit method

Use the Indonesian WAV source configuration `mswc_ind_wav_source` and inspect only the metadata fields:
- `keyword`
- `speaker_id`
- `is_valid`
- split name

Normalize keyword text using Unicode NFKC and lowercase, then compare exact equality with `hai` and `joko`. Do not use substring matching. Report counts per split, distinct speakers, and valid/invalid counts. Do not download, export, or commit audio bytes for this audit.

If the dataset framework requires fetching audio-containing Parquet shards, perform the audit in a temporary environment with only public corpus data; do not include the user's personal recordings. Do not put corpus audio in GitHub artifacts.

## Model implications

Even if both words exist, MSWC provides isolated word clips, not ready-made "Hai JOKO" continuous phrase recordings. It can help initialize a two-stage experimental detector, but the phrase boundary, timing window, acoustic variation, and false-activation behavior must be trained and evaluated separately.

Keep the production Android detector fail-closed. No model assets are approved and no wake-word accuracy claim is made yet.
