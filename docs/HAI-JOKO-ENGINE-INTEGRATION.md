# Hai JOKO Wake Word Engine Decision

Status: implementation choice recorded; runtime integration is not yet enabled.

## Selected engine candidate

Use Picovoice Porcupine for the first device prototype because its official Android SDK supports on-device keyword detection, custom keyword files, and a service-based Android demo.

Official references:
- Android quick start: https://picovoice.ai/docs/quick-start/porcupine-android/
- Android SDK: https://github.com/Picovoice/porcupine
- Android background service demo: https://github.com/Picovoice/porcupine/tree/master/demo/android/Service
- Model API: https://picovoice.ai/docs/model-api/porcupine/

The SDK requires a Picovoice AccessKey. A custom phrase requires a generated keyword model file (.ppn). The Android app must package the compatible model in app/src/main/assets or load it from an app-private location. Never commit the AccessKey or private credentials.

## Required inputs before enabling detection

1. A Picovoice AccessKey supplied locally by the app owner and stored using Android Keystore-backed encrypted storage. Do not add it to source code, Gradle files, GitHub Actions logs, or this repository.
2. A custom keyword model for the exact phrase "Hai JOKO", generated for Android.
3. Confirmation from Picovoice's current model documentation/console that the desired phrase and language/model configuration are supported. Do not assume Indonesian support or silently substitute an English model.
4. Confirmation of the applicable Picovoice plan, usage limits, and licensing terms for the intended distribution.

If the custom phrase/model is not available for the required language, stop and evaluate a different on-device engine rather than shipping a misleading feature.

## Android integration requirements

- Keep microphone ownership in one dedicated foreground service.
- Request RECORD_AUDIO at runtime and explain why before requesting it.
- Start listening only after an explicit user action while the app is visible and permission is granted.
- On Android versions requiring it, declare FOREGROUND_SERVICE and FOREGROUND_SERVICE_MICROPHONE and use foregroundServiceType="microphone". Keep target-SDK-specific restrictions in mind.
- Display an ongoing notification and clear in-app state while listening.
- Provide visible Start, Pause, and Stop controls. Stop must release the audio stream and SDK resources.
- Handle microphone privacy toggle, permission revocation, audio focus/recording conflicts, service errors, and process recreation.
- Do not upload or retain raw microphone audio. Only pass a detection event to the app.
- After detection, stop/release the wake-word audio capture before handing the turn to speech recognition, so two components never compete for the microphone.
- Do not claim guaranteed operation after force-stop, reboot, or OS/HyperOS termination. Background microphone use is controlled by Android and device firmware.

## Planned runtime flow

1. User enables wake-word mode from the visible JOKO AI screen.
2. App checks/request microphone permission.
3. App validates local AccessKey/model availability.
4. Dedicated microphone foreground service starts Porcupine.
5. On "Hai JOKO", service stops wake-word capture and posts a local detection event.
6. App opens the speech-capture stage and then sends the recognized text to the existing AI flow.
7. When the interaction ends, the service returns to listening only if the user left wake-word mode enabled; otherwise it stops.

## Acceptance tests on POCO F7

- Permission denied / granted / revoked.
- Missing or invalid AccessKey and missing model produce clear errors; never a fake Listening state.
- Phrase detection while app is visible, backgrounded, and screen-off (record actual HyperOS behavior).
- False-trigger and missed-trigger checks in quiet and ordinary room conditions.
- Incoming call, another app using microphone, microphone privacy toggle, screen lock, battery saver, and app process termination.
- Start/Pause/Stop repeatedly without duplicate services or leaked microphone sessions.
- Verify battery impact over a representative idle period.

## Current repository state

The repository currently contains the wake-word state enum/controller and a detector interface contract. It does not yet include the Porcupine dependency, model, AccessKey storage, microphone foreground service, or an operational detector. Keep UI status honest until all of these pieces are integrated and tested on the target phone.
