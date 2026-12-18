# sherpa-onnx Android integration plan

Review date: 2026-12-18
Target: JOKO AI on POCO F7 / Android

## Verified upstream facts

- sherpa-onnx provides Kotlin APIs for keyword spotting and supports Android.
- The official KWS sample creates a KeywordSpotter, creates an OnlineStream, captures mono 16 kHz PCM with AudioRecord, feeds float samples to the stream, and decodes while the recognizer is ready.
- The official Android AAR instructions build a local AAR from the matching sherpa-onnx Android release archive and copy the AAR into the app project. The instructions do not establish that an arbitrary Maven coordinate such as `com.github.k2-fsa:sherpa-onnx` is a valid dependency.
- The KWS sample's bundled examples are Chinese and English models. They are not evidence of Indonesian "Hai JOKO" recognition quality.

## Integration decision

Do not add an unverified Maven coordinate and do not switch the app's active detector until the Android AAR and matching native libraries are available and a Gradle build succeeds.

The current app keeps the existing openWakeWord dependency and adapter as a placeholder. The app must continue to report wake-word mode as unavailable when its model is absent.

## Intended AAR integration workflow

1. Select and pin one sherpa-onnx release. The upstream Android AAR README gives a release archive workflow; use the exact same version for the AAR and native libraries.
2. Build the Android AAR using the upstream instructions.
3. Place the resulting AAR at `app/libs/sherpa-onnx.aar`.
4. Add a Gradle flat-directory repository or another explicit local-AAR configuration and use `implementation files('libs/sherpa-onnx.aar')`. Do not invent a remote Maven coordinate.
5. Confirm the AAR contains the Kotlin API classes and that native libraries include arm64-v8a, which is required for the target POCO F7.
6. Build the Android app before writing the adapter against that exact API version.

Upstream build instructions:
https://github.com/k2-fsa/sherpa-onnx/tree/master/android/SherpaOnnxAar

## Adapter lifecycle contract

The detector interface now includes an optional `onListeningStarted()` callback. Implementations must invoke it only after:
- model and keyword stream initialization succeeds;
- AudioRecord is in STATE_INITIALIZED;
- startRecording() returns;
- AudioRecord reports RECORDSTATE_RECORDING.

The foreground service should publish LISTENING only from this callback. Model initialization alone is not sufficient.

On stop:
- stop the audio read loop;
- stop and release AudioRecord;
- wait for the worker to finish;
- release the keyword stream and model only after the worker has exited.

On any persistent read/inference failure, publish ERROR and release microphone resources. When the phrase is detected, stop capture before handing microphone ownership to Android speech recognition.

## Model assets

The app must not package the official Chinese or English sample models as a substitute. A model for the exact Indonesian phrase must be sourced or trained with documented licensing and evaluated on Indonesian speech.

Expected asset layout for a future approved transducer KWS model:
- `app/src/main/assets/wakeword/sherpa/encoder.onnx`
- `app/src/main/assets/wakeword/sherpa/decoder.onnx`
- `app/src/main/assets/wakeword/sherpa/joiner.onnx`
- `app/src/main/assets/wakeword/sherpa/tokens.txt`
- keyword configuration as required by the selected sherpa-onnx version/model.

Do not create placeholder ONNX files. Missing assets must result in MODEL_MISSING.

## Acceptance gates

- A clean Gradle build with the pinned AAR.
- App installs and launches on Android 15 / POCO F7.
- Start is user-initiated while the Activity is visible and RECORD_AUDIO permission is granted.
- LISTENING appears only after confirmed AudioRecord recording state.
- Pause/Stop releases microphone ownership.
- Detection stops capture before opening speech recognition.
- Indonesian test set documents false accepts/hour, false rejects, latency, CPU, memory, and battery impact.
- No raw microphone audio is uploaded or persisted by the runtime.

## Current status

The listener contract has been extended with the optional callback. No sherpa AAR, native library, model asset, adapter, APK build, or device test is claimed yet. The next implementation step depends on adding the pinned AAR and confirming its exact API in a successful build.
