# Hai JOKO Indonesian Wake-Word Model Decision

Status: research spike only. No model is approved for production and no Android APK build is authorized by this document.

## Current app behavior

- `WakeWordService` constructs `OpenWakeWordDetector`.
- `OpenWakeWordDetector` expects `app/src/main/assets/wakeword/hai_joko.onnx`.
- The asset is not present, so the adapter reports that the model is unavailable. The service intentionally releases the detector and stops rather than claiming to listen.
- The Sherpa-ONNX detector remains a prototype source set and is not wired into the foreground service.

## Harvard Edge candidate: source-code audit

The candidate is not a ready-made Indonesian "Hai JOKO" model.

- The multilingual KWS repository documents few-shot keyword spotting. Its inference entry point accepts a list of target keywords and a separate fine-tuned model path for each keyword.
- The training implementation explicitly says it only works for single-target models. Each target model is a three-class classifier: silence, unknown, and that one target word.
- The training path expects one-second, 16 kHz WAV samples and extracts a 1-second micro-spectrogram using a 30 ms window, 20 ms stride, and 40 feature bins.
- The transfer-learning code loads a TensorFlow/Keras base model, takes an intermediate layer (default used in the command is `dense_2`), freezes it, and trains a small classifier head.
- The public release includes `multilingual_context_73_0.8011.tar.gz` (about 82.9 MB) and `unknown_files.tar.gz` (about 51.7 MB). The release is from 2021. The model archive is a research checkpoint/package, not an Android ONNX/TFLite artifact verified by this project.
- The DataPerf speech example is a separate benchmark. It provides fixed embedding vectors for five target words per language and nontarget samples, and evaluates selection of training examples with a frozen classifier pipeline. It does not supply an online raw-audio inference model for arbitrary new Indonesian keywords.

Sources:
- https://github.com/harvard-edge/multilingual_kws
- https://github.com/harvard-edge/multilingual_kws/blob/main/multilingual_kws/run.py
- https://github.com/harvard-edge/multilingual_kws/blob/main/multilingual_kws/embedding/transfer_learning.py
- https://github.com/harvard-edge/multilingual_kws/releases/tag/v0.1-alpha
- https://github.com/harvard-edge/dataperf-speech-example

## Important consequence for "Hai JOKO"

A possible research design would train one detector for "hai" and another for "joko", then combine their streaming detections with a time-window/state machine. That is only a hypothesis, not an approved implementation. It may miss natural connected speech, trigger on unrelated speech, or fail when word boundaries differ. The phrase-level combination must be evaluated on held-out speakers and continuous Indonesian speech before any Android integration.

## Other candidate families

1. openWakeWord's documented pretrained support is English-oriented. Do not treat it as Indonesian-ready.
   - https://github.com/dscripka/openWakeWord
2. Sherpa-ONNX open-vocabulary KWS is based on a small ASR-style decoder and can accept custom phrases, but the available pretrained KWS model language coverage must be verified; open-vocabulary does not guarantee Indonesian acoustic recognition.
   - https://k2-fsa.github.io/sherpa/onnx/kws/
   - https://k2-fsa.github.io/sherpa/onnx/pretrained_models/
3. Google Research kws_streaming provides a mature streaming training/conversion workflow, including TensorFlow Lite deployment paths for phones. It is a potential engineering route for training a custom Indonesian phrase model, but requires a suitable Indonesian dataset and real training/evaluation.
   - https://github.com/google-research/google-research/tree/master/kws_streaming

## Evidence from the user's data

- The user's 20 positive and 20 negative WAV clips passed the app's basic PCM/mono/16 kHz/16-bit format checks.
- Those checks do not validate labels, speaker diversity, model quality, or false-accept performance.
- The completed canonical Indonesian MSWC metadata audit found no exact `hai` or `joko` keyword rows in the scanned `id_wav` train/validation/test splits.
- User recordings must remain private/local. Do not upload them to GitHub, Colab, or third-party services.

## Decision

- Do not create a placeholder `hai_joko.onnx`.
- Do not use the current English-oriented openWakeWord pipeline as if it were Indonesian-capable.
- Do not assume the available Sherpa pretrained KWS models recognize Indonesian reliably.
- Keep Harvard Edge as a research candidate only. Before using its release, inspect archive contents, checkpoint format, exact license, preprocessing compatibility, and whether the model can be exported to a supported mobile runtime.
- Compare it against a custom streaming model trained with Google's kws_streaming workflow only after a suitable, consented Indonesian dataset is available.
- Treat exact phrase detection as a separate requirement: "Hai" followed by "JOKO" must be detected in sequence with a bounded timing window and robust rejection of unrelated speech.

## Required gates before Android integration

1. Identify exact checkpoint, revision, license, checksum, and archive contents.
2. Verify Indonesian phonetic coverage and compatibility with "hai" and "joko".
3. Build phrase-level training/evaluation data with consented recordings, held-out speakers, separate sessions, realistic negative speech, and background noise. Keep personal recordings local.
4. Report false accepts per hour, missed detections, trigger latency, and robustness across speakers and environments.
5. Verify model conversion and runtime compatibility (TensorFlow Lite or ONNX), input sample rate, audio framing, tensor shape, memory, CPU, and battery use on POCO F7.
6. Verify Android lifecycle, microphone ownership/release, foreground notification, and screen-off behavior.
7. Only after all gates pass, integrate the real model and request a separate APK build.

## Build safety

The existing `android-build.yml` runs on every push to `feature/wakeword-foreground-service`. Research commits must stay on a separate research branch so they do not start an Android build. Do not manually dispatch the Android workflow until the user explicitly approves a build after model validation.
