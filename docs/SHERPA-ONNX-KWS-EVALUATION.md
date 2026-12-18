# Sherpa-ONNX keyword spotting evaluation for Hai JOKO

Review date: 2026-12-18
Target: native Kotlin Android app, minSdk 26, POCO F7 / HyperOS
Requirement: on-device keyword spotting for the Indonesian phrase "Hai JOKO", without a paid per-use AccessKey.

## Executive decision

Add sherpa-onnx as a serious runtime candidate for a controlled proof of concept. Do not replace the current openWakeWord adapter or ship a sherpa model yet.

Why it is promising:
- The upstream project documents keyword spotting (KWS) and an Android KWS application.
- Its KWS documentation describes open-vocabulary/customized keyword spotting: a keyword list can be supplied to the decoder without training a separate classifier for every phrase.
- The upstream Android sample explicitly creates and starts AudioRecord, then feeds audio frames to the keyword spotter. This gives the app a place to verify AudioRecord initialization and recording state rather than relying on an opaque library worker.
- The project supports Android and Kotlin/Java APIs and provides Android KWS examples.

Important limitation:
- The currently listed pretrained KWS models are Chinese/English or English. The existence of open-vocabulary keyword decoding does not prove reliable Indonesian acoustic recognition.
- "Hai JOKO" must be tested with Indonesian pronunciation, varied speakers, background speech, TV/music, and similar-sounding negative phrases.
- Do not treat a successful model initialization as proof of acceptable detection quality.

## Comparison with the current openWakeWord Android adapter

| Concern | openWakeWord Android port | sherpa-onnx KWS |
|---|---|---|
| On-device inference | Yes, ONNX pipeline | Yes, ONNX-based runtime |
| Android support | Kotlin port, API 26+ | Android app and Java/Kotlin APIs |
| Custom phrase | Custom ONNX classifier must be trained | Open-vocabulary KWS decoder accepts a keyword list |
| Audio capture visibility | AudioRecord is internal to library | Upstream Android sample owns AudioRecord directly |
| Explicit capture-state instrumentation | Not exposed by current adapter API | Can be implemented around AudioRecord state/start/read loop |
| Indonesian quality | No validated Indonesian model yet | No validated Indonesian KWS model yet |
| Current decision | Keep as fallback/reference | Preferred next proof-of-concept candidate, not production-approved |

## Proof-of-concept acceptance criteria

1. Pin an exact sherpa-onnx release and inspect its Android AAR/native ABI support before adding a dependency.
2. Verify the chosen model's origin, checksum, model license, and supported sample rate.
3. Initialize the KWS model before microphone capture; surface model initialization failures.
4. Create AudioRecord and verify its state is initialized.
5. Call startRecording and verify RECORDSTATE_RECORDING before publishing the app's LISTENING state.
6. Check AudioRecord.read return values and transition to ERROR on persistent read failures.
7. Stop the read loop, stop/release AudioRecord, and join the worker before opening Android speech recognition.
8. Use a 16 kHz mono PCM input only if it matches the selected model's documented feature configuration.
9. Run a repeatable test set with consented Indonesian speakers and negative examples.
10. Measure false accepts per hour, false rejects, detection latency, CPU, memory, and battery impact on POCO F7.
11. Test permission denial/revocation, microphone privacy toggle, audio contention, screen lock, and user-initiated pause/stop.
12. Do not upload or retain raw microphone audio in the runtime.

## Runtime architecture proposal

Keep the app's existing WakeWordDetector interface as the seam between the foreground service and inference implementation.

For a sherpa-based adapter:
- Model initialization is a distinct step and has an explicit success/failure result.
- AudioRecord initialization is a distinct step and must be checked.
- LISTENING is published only after AudioRecord reports RECORDSTATE_RECORDING.
- The audio worker reports read/inference failures to the service.
- Stop waits for the worker and releases AudioRecord before any other microphone client starts.
- The service remains opt-in and uses an ongoing microphone foreground-service notification with Pause and Stop actions.

Do not claim that the complete lifecycle is solved until the adapter and service pass the acceptance tests on the target phone.

## References

- KWS overview and Android app: https://k2-fsa.github.io/sherpa/onnx/kws/index.html
- Open-vocabulary KWS explanation: https://github.com/k2-fsa/sherpa/blob/master/docs/source/onnx/kws/index.rst
- Upstream Android KWS sample: https://github.com/k2-fsa/sherpa-onnx/blob/master/android/SherpaOnnxKws/app/src/main/java/com/k2fsa/sherpa/onnx/MainActivity.kt
- Project repository and supported platforms/APIs: https://github.com/k2-fsa/sherpa-onnx

## Status

Evaluation only. No sherpa dependency has been added, no model has been downloaded or bundled, and no APK/device test is claimed. The current app still has no trained or validated "Hai JOKO" model.
