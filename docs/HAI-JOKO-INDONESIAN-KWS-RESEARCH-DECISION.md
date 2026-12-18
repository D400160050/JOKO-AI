# Hai JOKO Indonesian Wake-Word Model Decision

Status: research spike only. No model is approved for production and no Android APK build is authorized by this document.

## Current app behavior

- `WakeWordService` constructs `OpenWakeWordDetector`.
- `OpenWakeWordDetector` expects `app/src/main/assets/wakeword/hai_joko.onnx`.
- The asset is not present, so the adapter reports that the model is unavailable. The service intentionally releases the detector and stops rather than claiming to listen.
- The Sherpa-ONNX detector remains a prototype source set and is not wired into the foreground service.

## Evidence reviewed

1. openWakeWord's upstream README says its current supported language is English. Its custom-model guide describes a training pipeline requiring at least several thousand positive samples (the example configuration recommends 20,000 or more) and substantial negative audio. This makes the current 20 positive + 20 negative user recordings a pilot only, not a production training set.
   - https://github.com/dscripka/openWakeWord
   - https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml

2. Sherpa-ONNX documents open-vocabulary KWS, but the currently listed pretrained KWS models are Chinese and English. Its docs explain that custom keywords can be supplied without retraining only when using a compatible acoustic/token model; this does not establish Indonesian acoustic coverage.
   - https://k2-fsa.github.io/sherpa/onnx/kws/
   - https://k2-fsa.github.io/sherpa/onnx/pretrained_models/

3. Harvard Edge's multilingual KWS project is a credible research candidate. Its project describes few-shot KWS and the MSWC corpus. A related DataPerf speech example explicitly includes Indonesian embeddings from a pretrained KWS feature extractor and an Indonesian target/nontarget classification task. This supports investigating an Indonesian-capable embedding model, but does not by itself prove that a ready-to-deploy streaming Android model can detect the exact continuous phrase "Hai JOKO".
   - https://github.com/harvard-edge/multilingual_kws
   - https://github.com/harvard-edge/dataperf-speech-example

4. The completed canonical Indonesian MSWC metadata audit in this repository found no exact `hai` or `joko` keyword rows in its scanned `id_wav` train/validation/test splits. Therefore that config cannot directly supply positive examples for these exact words.

## Decision

- Do not create a placeholder `hai_joko.onnx`.
- Do not use the current English-only openWakeWord pipeline as if it were Indonesian-capable.
- Do not assume the Sherpa English/Chinese pretrained KWS model recognizes Indonesian reliably.
- Keep Harvard Edge multilingual/few-shot KWS as the primary research candidate, subject to a source-code, checkpoint, license, Indonesian phonetic coverage, and export/runtime audit.
- Treat exact phrase detection as a separate requirement: "Hai" followed by "JOKO" must be detected in sequence, with a bounded timing window and robust rejection of unrelated speech. A model that classifies isolated words is not automatically a phrase wake-word model.

## Required gates before Android integration

1. Identify the exact multilingual checkpoint, revision, license, and checksum.
2. Verify that its feature extractor supports Indonesian speech and can represent both "hai" and "joko"; document the token/phoneme assumptions.
3. Build a phrase-level detector using consented, locally retained recordings and properly separated speaker/session train, validation, and test sets. Do not upload the user's private recordings to GitHub, Colab, or third-party services.
4. Evaluate held-out speakers, Indonesian conversational negatives, similar-sounding phrases, background noise, and quiet speech.
5. Report false accepts per hour, missed detections, trigger latency, CPU/RAM, and battery use on the target POCO F7.
6. Verify Android input sample rate, audio framing, tensor shape, model loading, lifecycle, microphone release, and screen-off behavior.
7. Only after all gates pass, integrate the real model and request a separate APK build.

## Current data limitation

The user's 20 positive and 20 negative WAV clips passed the app's basic PCM/mono/16 kHz/16-bit format checks. Those checks do not validate labels, speaker diversity, model quality, or false-accept performance. They are not sufficient evidence for production readiness.

## Build safety

The existing `android-build.yml` runs on every push to `feature/wakeword-foreground-service`. Research commits must stay on a separate research branch so they do not start an Android build. Do not manually dispatch the Android workflow until the user explicitly approves a build after model validation.
