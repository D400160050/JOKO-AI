# Hai JOKO — Indonesian MSWC metadata audit status

Review date: 2026-12-18

## Verified from the current public dataset card

The SEACrowd MSWC dataset card lists language code `ind` (Indonesian), the CC-BY-4.0 license, and the source MSWC dataset. The public repository contains a dataset loader script and metadata card. The card's language list is `cnh`, `ind`, and `vie`; it does not publish per-keyword counts in the README.

Sources:
- Dataset card: https://huggingface.co/datasets/SEACrowd/mswc
- Loader source: https://huggingface.co/datasets/SEACrowd/mswc/blob/main/mswc.py
- License file: https://huggingface.co/datasets/SEACrowd/mswc/blob/main/LICENSE

## Exact word counts remain unverified

No count for `hai` or `joko` is published in the dataset card or repository file listing. Therefore:
- Indonesian is included: verified.
- Exact `hai` count: unknown.
- Exact `joko` count: unknown.
- Distinct speakers for either word: unknown.
- Train/validation/test counts for either word: unknown.

Do not state or infer counts from the language's total duration.

## Metadata fields to inspect

The loader's source schema includes word-level metadata such as keyword and speaker identity. A valid count audit must read the Indonesian source split metadata, normalize text consistently (Unicode NFKC + lowercase), compare exact word equality, and report valid/invalid clips and unique speaker IDs by split. Substring matches are not acceptable.

## Why no automated count is claimed yet

The public card and source listing alone do not expose the row-level Indonesian metadata values. This repository change therefore records the verified dataset availability and the remaining audit rather than fabricating results. A reproducible metadata-only query must be run against the actual Indonesian split before selecting the phrase-training strategy.

## Training implications

Even if both isolated words exist, the corpus consists of word-level samples. It does not provide ready-made continuous "Hai JOKO" phrase examples. A two-stage phrase detector would be a new model design requiring phrase timing, held-out speaker tests, and negative Indonesian speech evaluation.

The user's local WAVs remain private and must not be uploaded to GitHub, Colab, or public dataset services.

## Current status

| Gate | Result |
|---|---|
| Indonesian language listed | Verified |
| Dataset license listed | CC-BY-4.0 |
| Exact `hai` count | Unknown |
| Exact `joko` count | Unknown |
| Speaker/split counts | Unknown |
| Phrase-level model | Not trained |
| Android runtime integration | Not approved |
| POCO F7 accuracy and battery | Not tested |
