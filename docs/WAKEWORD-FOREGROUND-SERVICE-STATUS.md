# Hai JOKO foreground-service implementation notes

Branch: `feature/wakeword-foreground-service`

## Implemented in source

- Added a dedicated `WakeWordService`; it is the only component intended to own the microphone for wake-word mode.
- Declared `FOREGROUND_SERVICE_MICROPHONE` and a `microphone` foreground-service type in the manifest.
- Added explicit in-app controls to enable, pause, and stop wake-word mode.
- The app requests `RECORD_AUDIO` at runtime before starting the service.
- The service displays a persistent notification with pause and stop actions while active.
- Detector callbacks update a persisted status; microphone capture is stopped after a detection before the user opens the app.
- The service is opt-in and uses `START_NOT_STICKY`; it does not silently restart microphone capture after process death.
- The detector reports a missing custom model rather than substituting an unrelated English wake phrase.

## Not implemented / not validated yet

- The project-owned `wakeword/hai_joko.onnx` model is still absent. The new UI therefore cannot yet provide real Hai JOKO detection.
- No APK build or device test was run in this step, as requested. Kotlin compilation, dependency resolution, Android 14+ foreground-service behavior, and POCO F7 / HyperOS behavior remain unverified.
- The notification's detected state currently asks the user to open the app; it does not yet start a command-recognition session automatically.
- Model loading, inference error reporting, audio contention, battery impact, and false-trigger performance still require tests.
- The model must be trained and validated for Indonesian "Hai JOKO" using consented, appropriately licensed audio. Do not package openWakeWord's bundled pretrained models as a substitute; their model license is non-commercial/share-alike.

## Next work

1. Complete the detector/service error and lifecycle review, then validate compilation when the user is ready for the build phase.
2. Prepare the custom Indonesian training/evaluation dataset and model pipeline.
3. Only after the custom model passes offline evaluation, connect detection to a short user-facing command-capture flow.
4. Continue with the JOKO-CHAN 3D asset and renderer integration.
