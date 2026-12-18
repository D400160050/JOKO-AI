# sherpa-onnx Android prototype integration notes

Date: 2026-12-18
Branch: feature/wakeword-foreground-service

## Current implementation boundary

The sherpa-onnx adapter is an experimental prototype only. It is not wired into the default app source set and is not the production detector. The default Gradle dependency remains the existing openWakeWord Android port.

The shared `WakeWordDetector.Listener` now provides a backward-compatible `onListeningStarted()` callback. The service can publish LISTENING only when a detector invokes this callback after positively confirming that microphone capture is active. The current openWakeWord adapter does not provide that confirmation, so its service state correctly remains STARTING.

## sherpa-onnx Android dependency

Do not guess a Maven coordinate. The upstream Android sample uses an Android AAR distribution/build flow. Before integrating:
1. Pin a sherpa-onnx release.
2. Obtain/build the matching Android AAR for supported device ABIs.
3. Verify its provenance, checksum, license and included JNI libraries.
4. Add it as a local AAR dependency.
5. Confirm Kotlin API signatures against that exact AAR.
6. Compile the project and run device tests.

## Model assets required

A transducer KWS model requires a mutually compatible set of:
- encoder.onnx
- decoder.onnx
- joiner.onnx
- tokens.txt

No Indonesian "Hai JOKO" model has been validated or bundled. An English or Chinese sample model is not an acceptable substitute.

## Audio lifecycle requirements

A future adapter must:
- initialize the model and expose initialization errors;
- initialize AudioRecord and check STATE_INITIALIZED;
- call startRecording and verify RECORDSTATE_RECORDING before calling onListeningStarted();
- check AudioRecord.read results and report persistent failures;
- stop capture, release AudioRecord, and join the worker before opening speech recognition or releasing native model resources;
- keep capture opt-in and visible through the foreground notification, with pause and stop actions.

## Known risks

- Model architecture, feature dimension, sample rate and keyword format must match the selected model exactly.
- Keyword score/threshold must be tuned on a consented Indonesian evaluation set, not guessed.
- Worker shutdown must be tested when AudioRecord.read is blocked.
- Native model release must never race an active inference worker.
- No APK build or device test is claimed for the experimental adapter.

## Current status

- Shared listener callback contract: implemented.
- Service callback-driven LISTENING state: implemented.
- Existing openWakeWord adapter: cannot confirm active microphone state; remains STARTING.
- sherpa-onnx AAR: not added.
- Indonesian model: not available.
- APK/device test: not run.
