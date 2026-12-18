# Android wake-word runtime audit — required before microphone service

Target: POCO F7 / Android 15-based HyperOS
Audited dependency: com.github.msnilsen:openwakeword-android:0.1.0
Status: source review only; no successful Gradle build or device test is claimed.

## Confirmed API and pipeline

The upstream README documents:
- Builder.setModelAsset(path), setThreshold(value), setDebounceMs(ms), build()
- detector.start { score -> ... }, stop(), release()
- 16 kHz mono AudioRecord capture
- ONNX pipeline: mel spectrogram, speech embedding, custom wake-word classifier
- custom classifier tensor input [1, 16, 96], output [1, 1]
- Android API 26+ and RECORD_AUDIO permission

Reference: https://github.com/msnilsen/openwakeword-android

## Important lifecycle findings in upstream source

1. Builder.build() constructs a wrapper; it does not create ONNX sessions.
2. ONNX sessions are created inside the processing thread after start() is called.
3. Exceptions in the worker are logged, not delivered through a public error callback.
4. If AudioRecord initialization fails, the worker logs and returns; the app does not receive a structured start-failed event.
5. stop() sets a flag, joins for up to 3 seconds, then clears the thread reference. It does not report whether the worker actually terminated.
6. Inference-stage failures may be logged and skipped or represented as a zero score, making them indistinguishable from ordinary non-detection to the caller.

Therefore, the current app adapter's prepare() can confirm only that the custom asset exists and the wrapper can be built. It cannot certify that ONNX models load or that microphone capture starts. The UI/service must not present this as verified LISTENING readiness.

## Required runtime decision

Before a production microphone foreground service is enabled, do one of the following:

A. Maintain a small, attributed project-local fork/patch of the Android library that exposes:
- onModelsLoaded()
- onAudioCaptureStarted()
- onStartFailed(cause)
- onProcessingFailed(cause)
- a stopAndJoin() result that confirms the audio worker has terminated

B. Select another Android runtime whose public API reports those lifecycle/error events and whose custom classifier contract is compatible.

Do not solve this by showing LISTENING immediately after calling start(). The app now uses STARTING after service promotion and keeps the notification explicit that microphone readiness is not yet verified. The current upstream API still cannot promote this state to verified LISTENING; that requires a runtime patch or replacement with lifecycle callbacks. Foreground-service promotion exceptions now move the app to ERROR and stop the service.

## App integration acceptance tests

- Missing custom classifier asset => MODEL_UNAVAILABLE.
- Corrupt/incompatible ONNX => ERROR, not silent non-detection.
- Missing RECORD_AUDIO permission => PERMISSION_REQUIRED.
- AudioRecord initialization failure => visible ERROR.
- Successful model load and AudioRecord start => LISTENING.
- Stop requested => wait for worker termination before opening speech recognition.
- Stop timeout => do not open a second microphone client; surface ERROR and recover safely.
- Permission revoked or microphone privacy disabled => stop and update notification.
- Verify screen-off, battery saver, interruption, pause/resume, and explicit stop on POCO F7.

## Current project configuration notes

- app/build.gradle currently sets compileSdk 35, targetSdk 33, minSdk 26 and Java/Kotlin target 17.
- AndroidManifest declares RECORD_AUDIO, FOREGROUND_SERVICE, FOREGROUND_SERVICE_MICROPHONE, and a WakeWordService microphone type.
- A manifest declaration alone does not implement the service or establish that Android will permit microphone startup from every app state.
- targetSdk 33 is a prototype setting; revisit target SDK and current Android microphone foreground-service restrictions before release.
- On Android 14+ (API 34+), microphone foreground services are subject to while-in-use restrictions. The app should start this service only from a visible, user-initiated activity flow; a granted RECORD_AUDIO check alone does not authorize background creation. See the Android restrictions reference below.

## References

- Android port README: https://github.com/msnilsen/openwakeword-android
- Android port implementation: https://github.com/msnilsen/openwakeword-android/blob/main/openwakeword/src/main/java/com/openwakeword/OpenWakeWord.kt
- Android 14 foreground-service type requirements: https://developer.android.com/about/versions/14/changes/fgs-types-required
- Android while-in-use restrictions: https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start
- Android foreground-service microphone type and runtime prerequisites: https://developer.android.com/about/versions/14/changes/fgs-types-required
