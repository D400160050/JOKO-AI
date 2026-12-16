# Hai JOKO: no-paid-key engine evaluation

Decision date: 2026-12-17
Target: native Kotlin Android app, minSdk 26, POCO F7 / HyperOS
Requirement: fully on-device wake-word detection for the exact phrase "Hai JOKO", with no per-use AccessKey.

## Recommendation

Do not integrate Porcupine for this requirement: it introduces a vendor AccessKey and custom keyword model workflow.

Use a self-trained, phrase-specific keyword-spotting model with an open Android inference runtime. Keep the runtime replaceable behind the existing `WakeWordDetector` interface. First candidate for a technical spike: ONNX Runtime Mobile with a compact custom classifier. The model must be trained and validated specifically for Indonesian pronunciation of "Hai JOKO"; do not ship a model trained for another phrase as a substitute.

An Android port of openWakeWord exists and demonstrates that an ONNX streaming pipeline can run locally on Android API 26+. It has built-in English phrases and supports loading custom ONNX classifiers. Its code is Apache-2.0, but the bundled pretrained models are CC BY-NC-SA 4.0. We must not bundle those pretrained models in this project. The upstream project also states that its supported pretrained models are currently English-only. Therefore, treat this port as a proof-of-concept/runtime candidate, not as a ready-made Indonesian "Hai JOKO" solution.

References:
- Android Kotlin port: https://github.com/msnilsen/openwakeword-android
- Upstream training, language support and licensing: https://github.com/dscripka/openWakeWord
- Android microphone foreground-service requirements: https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start
- Android 14 foreground-service type requirements: https://developer.android.com/about/versions/14/changes/fgs-types-required

## Candidate comparison

| Candidate | No paid AccessKey | Android fit | "Hai JOKO" readiness | Decision |
|---|---|---|---|---|
| Porcupine | No; AccessKey required | Official Android SDK | Custom phrase/model required | Reject for current cost requirement |
| openWakeWord Android port | Yes for local inference | Kotlin port, API 26+, ONNX Runtime | Custom ONNX classifier required; upstream pretrained models English-only | Best first technical spike, subject to custom-model feasibility and license review |
| Android SpeechRecognizer | No vendor key in app | Native Android API | Not a dedicated always-on wake-word engine; service/offline behavior varies by device | Do not use as always-listening detector |
| Custom TensorFlow Lite/ONNX KWS | Yes | Native Android inference possible | Must build and validate our own phrase model | Fallback if openWakeWord custom Indonesian model is not robust |

## Model and licensing rules

- Do not include openWakeWord's bundled pretrained phrase models: their model license is CC BY-NC-SA 4.0.
- The openWakeWord code is Apache-2.0; that does not automatically change the license of its pretrained weights.
- A custom model must use training audio and generated data with documented rights and consent.
- Confirm licenses of every training dataset, embedding model, and exported model before redistributing the APK.
- Do not use private voice recordings without the speaker's explicit permission.
- Do not claim Indonesian support based only on successful model loading. Validate varied Indonesian speakers, speaking rates, microphones, room noise, and similar-sounding negative phrases.
- No cloud inference, audio upload, or raw-audio retention.

## Model acceptance gate

Before connecting a model to the app, record:
1. Exact model source, version, checksum, and license.
2. Input sample rate, channel count, PCM format, frame length, and tensor shape.
3. Detection threshold and cooldown.
4. False accepts per hour and false rejects across a documented test set.
5. Performance on POCO F7: CPU use, memory, detection latency, and battery drain.
6. Results for quiet room, normal conversation, TV/music, and screen-off conditions.

If no suitable model meets the target, keep wake-word mode marked unavailable and continue using the existing tap-to-talk flow. Do not fake a Listening state.

## Android integration plan

1. Add a microphone-specific foreground service, separate from the current overlay-only CompanionService.
2. Start it only from a visible Activity after explicit user action and RECORD_AUDIO permission.
3. Declare the microphone foreground-service type and permissions for the selected target SDK. Android 14+ enforces the microphone type and while-in-use permission rules.
4. Show an ongoing notification and visible Start / Pause / Stop state.
5. Ensure exactly one component owns the microphone. On wake-word detection, stop/release the detector's capture before starting speech recognition.
6. Handle permission revocation, microphone privacy toggle, audio contention, service errors, screen lock, battery saver, and HyperOS process management.
7. Do not promise wake-word operation after force-stop, reboot, or OS termination. Android restricts starting microphone foreground services from the background; start from a user-visible action.

## Current status

The repository currently has a detector interface, state controller, and encrypted credential-storage helper. No inference dependency, phrase model, microphone service, or working wake-word detection has been added. The next implementation step is a small ONNX Runtime proof-of-concept using a legally usable model, followed by model-specific Indonesian validation before UI integration.


## Previous Porcupine proposal superseded

The earlier Porcupine proposal is superseded by this no-paid-AccessKey evaluation. Do not add Porcupine unless the project owner later changes the cost requirement.


## Implementation gate

See [JOKO-WAKE-WORD-TECHNICAL-DESIGN.md](JOKO-WAKE-WORD-TECHNICAL-DESIGN.md) for the verified Android-port API, custom Indonesian model requirements, microphone foreground-service constraints, privacy rules, state model, and POCO F7 acceptance tests. The adapter API is documented upstream, but dependency resolution, APK build, custom-model inference, and device behavior remain unverified. Do not expose wake-word mode as active until those gates pass.
