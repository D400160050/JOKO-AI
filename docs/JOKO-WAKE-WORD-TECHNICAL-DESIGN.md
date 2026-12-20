# JOKO AI — Hai JOKO Wake-Word Technical Design

Status: design / implementation gate
Target device: POCO F7 (HyperOS)
Target phrase: Indonesian "Hai JOKO"
Privacy: on-device inference only; no raw audio upload or retention

## 1. Verified runtime candidate

The project currently evaluates `com.github.msnilsen:openwakeword-android:0.1.0`.
Its published README documents a Kotlin API with:
- `OpenWakeWord.Builder(context)`
- `setModelAsset(path)`, `setThreshold(value)`, `setDebounceMs(ms)`, `build()`
- `start { score -> ... }`, `stop()`, and `release()`

The library captures 16 kHz mono audio with AudioRecord and runs its mel-spectrogram, speech-embedding, and classifier stages locally through ONNX Runtime. Custom classifiers must follow the openWakeWord pipeline and documented tensor contract: input [1, 16, 96], output [1, 1].

This confirms the adapter API, not that the JOKO dependency resolves or that a custom model works on the target phone. Those still require a successful Android build and device test.

## 2. Phrase model is a hard dependency

The app must not use HEY_JARVIS, ALEXA, or HEY_MYCROFT as a substitute for "Hai JOKO". The upstream bundled phrase models are English examples and are not the requested phrase.

Required future asset:
`app/src/main/assets/wakeword/hai_joko.onnx`

The asset must be trained specifically for Indonesian pronunciation of "Hai JOKO", with a documented provenance, checksum, and license. Training data must be consented and lawfully usable. Validate with multiple consenting speakers and negative phrases before shipping. Do not commit a placeholder or an unrelated model under this filename.

Acceptance evidence must include false activations per hour, missed detections, quiet/normal/noisy-room results, detection latency, CPU/memory, and battery impact on POCO F7.

## 3. Android service ownership and privacy

Use a dedicated `WakeWordService` for microphone capture. Do not combine microphone capture with the existing overlay-only `CompanionService`.

- Start only after the user explicitly enables wake-word mode in a visible Activity and grants `RECORD_AUDIO`.
- Show a persistent foreground-service notification with clear active/paused/stopped state and a stop action.
- Declare `FOREGROUND_SERVICE_MICROPHONE` and `android:foregroundServiceType="microphone"` when targeting Android 14+; retain `RECORD_AUDIO`.
- Start the microphone foreground service while the Activity is visible. Android 14+ applies while-in-use restrictions to microphone foreground services.
- Pause/stop immediately on permission loss, service teardown, microphone privacy disablement, or unrecoverable audio/model errors.
- Do not upload, log, or persist microphone samples. Keep only the minimum transient in-memory audio buffer required by inference.
- Never claim always-on after force-stop, reboot, or OS process termination.

## 4. One microphone owner

The wake-word detector owns the microphone while armed. On detection:
1. Stop the detector and wait for its audio capture loop to finish.
2. Transition UI/service state to detected.
3. Only then start the app's speech-recognition flow.
4. After the user interaction finishes, ask for or apply the configured re-arm behavior.

Never run AudioRecord wake-word capture and Android speech recognition concurrently.

## 5. State model

- STOPPED: no microphone capture.
- PERMISSION_REQUIRED: user must grant microphone permission.
- MODEL_UNAVAILABLE: custom phrase model missing or invalid.
- READY: model prepared; microphone not active.
- LISTENING: foreground service active and detector owns microphone.
- DETECTED: phrase matched; detector has stopped before speech recognition.
- ERROR: permission, audio, model, or service failure.

The UI must derive state from actual service/detector callbacks. In particular, missing model must never be shown as LISTENING.

## 6. Implementation sequence

1. Keep one adapter behind `WakeWordDetector`; remove duplicate adapter code.
2. Verify dependency resolution and assembleDebug on CI or a local Android build environment.
3. Build and validate the custom Indonesian phrase model separately; record license and test evidence.
4. Implement the microphone foreground service and notification lifecycle.
5. Connect the UI with explicit opt-in, permission handling, and truthful states.
6. Integrate stop-before-speech-recognition handoff.
7. Test on POCO F7 / HyperOS: foreground, screen-off, battery saver, audio interruptions, permission revocation, pause/resume, and stop.
8. Only mark the feature ready after model tests, build tests, and device tests pass.

## 7. Current limitations

At the time of this design:
- The custom `hai_joko.onnx` asset is not present.
- The repository has no dedicated microphone foreground service.
- The Android manifest currently declares only the overlay service type.
- No successful build or POCO F7 device test has been recorded for wake-word detection.

Therefore the existing tap-to-talk path remains the working voice interaction. Wake-word mode must remain unavailable until its model and service are implemented and verified.

## References

- Android port README and API: https://github.com/msnilsen/openwakeword-android
- Android port source: https://github.com/msnilsen/openwakeword-android/blob/main/openwakeword/src/main/java/com/openwakeword/OpenWakeWord.kt
- Upstream training and model project: https://github.com/dscripka/openWakeWord
- Android microphone foreground-service requirements: https://developer.android.com/about/versions/14/changes/fgs-types-required
- Android while-in-use restrictions: https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start


## 8. Runtime source audit — additional blockers

Source reviewed from the upstream Android port (main branch, README and `OpenWakeWord.kt`):

- The documented builder methods and callback API match the adapter's method calls.
- `build()` only creates the wrapper. ONNX sessions are initialized later inside the background thread in `start()`; therefore the app's current `prepare()` method only checks that the classifier asset exists and builds the wrapper. It does **not** prove that ONNX models load successfully. Do not map this to a fully validated READY state.
- The upstream `start()` implementation catches processing exceptions internally and logs them. It does not expose a structured error callback to the app for every initialization/audio failure. An AudioRecord initialization failure can return from the worker without a user-facing failure event. This is not sufficient for a reliable foreground service without an upstream fix or a maintained fork.
- `stop()` joins the processing thread for up to 3 seconds. Service teardown and handoff to Android speech recognition must account for this and verify the thread has actually stopped before opening another microphone client.
- The library README documents the runtime as API 26+ and the model input/output shapes, but this source audit is not a successful dependency-resolution or device-build test.

### Required decision before service implementation

Do not wire the current adapter into a production-style always-listening service yet. First do a small runtime spike in a disposable test Activity/build:
1. Confirm JitPack resolves `com.github.msnilsen:openwakeword-android:0.1.0` with this project's Gradle/AGP/Kotlin versions.
2. Confirm the AAR contains the mel and embedding assets expected by the source.
3. Confirm the custom model can be loaded and the library reports initialization/audio errors in a way the app can observe.
4. If errors remain log-only, maintain a small fork/patch that surfaces startup failure and confirms microphone-thread shutdown, or choose a runtime with observable lifecycle/error callbacks.
5. Only after those checks, implement the microphone foreground service and user controls.

This order prevents a notification from claiming "Listening" when model initialization or microphone capture silently failed.
