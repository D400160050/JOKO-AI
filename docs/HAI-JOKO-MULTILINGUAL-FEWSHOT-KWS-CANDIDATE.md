# Hai JOKO — multilingual few-shot KWS research candidate

Status: research candidate only. No model has been trained or validated for this app.

## Candidate

Harvard Edge's multilingual_kws project publishes a few-shot keyword spotting method ("Few-Shot Keyword Spotting in Any Language", Interspeech 2021), a Colab tutorial, and links to the Multilingual Spoken Words Corpus (MSWC).

- Repository: https://github.com/harvard-edge/multilingual_kws
- Tutorial: https://colab.research.google.com/github/harvard-edge/multilingual_kws/blob/main/multilingual_kws_intro_tutorial.ipynb
- Corpus portal: https://mlcommons.org/words
- Paper: https://www.isca-archive.org/interspeech_2021/mazumder21_interspeech.pdf

This is a more relevant research lead than assuming an English-only wake-word system supports Indonesian. It is not proof that Indonesian "Hai JOKO" phrase detection or Android deployment will work.

## Feasibility gates

1. Verify that the current MSWC release includes Indonesian recordings and useful phonetic/keyword coverage.
2. Verify licenses separately for corpus audio, code, pretrained embeddings, and derived weights.
3. Verify that the few-shot method supports the complete two-word phrase "Hai JOKO", not only isolated words.
4. Verify supported runtime versions, reproducibility, and an export route compatible with Android.
5. Use speaker/session-separated held-out evaluation. The current 20 positive + 20 negative clips are a pilot and cannot be both training and final test data.
6. Test ordinary Indonesian speech and similar-sounding negative phrases; report false accepts/hour and false rejects.
7. Measure latency, CPU, memory, and battery on POCO F7.
8. Keep personal WAVs local. Do not upload them to Colab or commit them to GitHub.

## Limitations

- Published aggregate results do not guarantee performance for this phrase or Indonesian.
- Word-level corpus clips may not represent natural phrase timing or prosody.
- A Colab notebook is a training environment, not a finished Android detector.
- Compatibility with the app's current Sherpa-ONNX or openWakeWord interface is not established.

## Go / no-go

Only run a small feasibility experiment after Indonesian corpus coverage, license, phrase support, and export path are verified. Keep the production detector fail-closed until the candidate passes held-out tests and device measurements. Do not create placeholder model assets or claim wake-word readiness.
