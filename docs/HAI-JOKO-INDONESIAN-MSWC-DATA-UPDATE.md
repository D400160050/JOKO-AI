# Hai JOKO — Indonesian MSWC data availability update

Review date: 2026-12-18
Status: dataset source confirmed; target-word coverage and model training remain unverified.

## Confirmed Indonesian data

The current MLCommons Multilingual Spoken Words Corpus documentation lists Indonesian among its 50 languages. The Hugging Face dataset card reports Indonesian as a medium-resource language with approximately 11 hours of audio. It supports loading Indonesian directly using the language code `id` and WAV format at 16 kHz.

Official sources:
- MLCommons dataset page: https://mlcommons.org/datasets/multilingual-spoken-words/
- Hugging Face dataset card: https://huggingface.co/datasets/MLCommons/ml_spoken_words
- Dataset paper: https://datasets-benchmarks-proceedings.neurips.cc/paper/2021/hash/fe131d7f5a6b38b23cc967316c13dae2-Abstract-round2.html

The corpus is CC-BY 4.0. Preserve attribution and check the current dataset terms and any mirror-specific download conditions before redistribution or publication.

## Important distinction

MSWC consists of word-level audio clips, typically one second each. The existence of Indonesian audio does not prove that the words `hai` and `joko` are both present, have sufficient examples, or represent the exact intended pronunciation.

The small introductory microset remains English/Spanish only; it is not the Indonesian dataset.

## Next dataset audit

Before training, inspect only the Indonesian metadata/index to determine:
1. Whether the exact target words `hai` and `joko` exist (including case/normalization).
2. Number of clips per target word and official train/validation/test split counts.
3. Whether clips are distinct speakers/sessions and suitable for a phrase detector.
4. Whether any data filtering or alignment quality flags are documented.

Do not download the full 124 GB corpus when a language-specific dataset/index is sufficient. The Indonesian subset is listed at approximately 0.1 GB in the current dataset catalog, but verify actual download size before proceeding.

## Proposed experiment after metadata passes

A two-stage candidate can be explored: detect `hai`, then detect `joko` within a short bounded interval, with reset/timeout and negative phrase handling. This is a new phrase-level design, not an existing turnkey feature of the repository. Evaluate it on continuous held-out Indonesian audio and similar-sounding negatives.

The user's 20 positive and 20 negative WAV files remain a small pilot set. Keep them on-device; do not upload them to Colab or GitHub. Reserve them for private evaluation where possible.

## Current go/no-go

- Indonesian corpus exists: YES.
- Exact `hai` word coverage: NOT YET CHECKED.
- Exact `joko` word coverage: NOT YET CHECKED.
- Phrase-level model: NOT TRAINED.
- Android export/runtime compatibility: NOT VERIFIED.
- POCO F7 accuracy/battery: NOT TESTED.

Do not create placeholder model files or claim wake-word readiness.
