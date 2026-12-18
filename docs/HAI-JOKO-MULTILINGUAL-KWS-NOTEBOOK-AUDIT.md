# Hai JOKO — multilingual KWS candidate: notebook audit

Review date: 2026-12-18
Candidate: https://github.com/harvard-edge/multilingual_kws

## Findings from the published introductory Colab notebook

The notebook describes the full Multilingual Spoken Words Corpus (MSWC) as 50 languages and cites CC-BY 4.0 for the corpus. However, the tutorial's downloadable "microset" is explicitly limited to English and Spanish:
- English: 31 keywords
- Spanish: 20 keywords

Therefore, the tutorial microset is not an Indonesian training dataset. The notebook cannot be run unchanged to train "Hai JOKO" in Indonesian.

The notebook downloads:
- Google Speech Commands for English background noise
- the English/Spanish MSWC microset
- a pretrained multilingual embedding model
- an unknown-keyword bank

It then converts MSWC Opus clips to 16 kHz WAV. This indicates the demo is a research/training workflow with substantial dataset preparation, not an on-device phone workflow.

## Phrase support concern

The repository's inference interface accepts a list of target keywords and a separate model path for each keyword. Its training function accepts one `keyword` target and a directory of one-second WAV samples. This is word-centric. It does not establish turnkey training of a natural two-word phrase as one continuous wake phrase.

A two-stage detector (word A then word B within a time window) would be a different design and would need its own validation. It must not be assumed to work merely by passing "Hai JOKO" as a string.

## Updated decision

- Do not use the tutorial's English/Spanish microset for Indonesian training.
- Do not assume full MSWC has usable Indonesian examples until its current language metadata and download index are inspected.
- Do not claim phrase-level "Hai JOKO" support from this repository without implementing and testing an explicit phrase strategy.
- Keep the candidate as research-only. No model assets or Android integration are approved.

## What is still required

1. Verify Indonesian language availability and word coverage in the current full MSWC release.
2. Review the dataset license and model/code licenses at the exact revisions used.
3. Determine if the embedding model supports Indonesian phonetic/acoustic variation.
4. Design phrase-level detection and evaluate against similar-sounding Indonesian negatives.
5. Export to a documented Android-compatible runtime and test on POCO F7.
6. Report false accepts/hour, false rejects, latency, CPU, RAM, and battery.

## Project data privacy

The user's WAV recordings remain on their phone. Do not upload them to Colab, MSWC, or GitHub as part of this feasibility check.
