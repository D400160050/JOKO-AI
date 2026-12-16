# Android Foundation and "Hai JOKO" Wake-Word Plan

This document records the implementation order for the existing JOKO AI Android app. It is designed around the current Kotlin Activity + floating CompanionService baseline and the approved JOKO-CHAN character.

## Current baseline inspected

- MainActivity already provides text chat, manual speech recognition, Indonesian text-to-speech, saved chat history, and settings.
- CompanionService already displays the floating character in a foreground service.
- AndroidManifest declares RECORD_AUDIO, overlay, notification, and foreground-service permissions.
- CharacterState.kt provides character animation state names.
- WakeWordState.kt now provides UI-independent lifecycle states only. It does not capture audio or detect a phrase.

## Phase 1 — Stabilize Android foundation

1. Confirm compile/target SDK, minimum Android version, Gradle plugin, and Kotlin version before adding dependencies.
2. Keep microphone capture out of MainActivity. One dedicated service should own the microphone while wake-word mode is enabled.
3. Add explicit UI controls: Enable wake word, Pause, Stop, and a visible status indicator.
4. Request RECORD_AUDIO at runtime and explain why it is needed before enabling the feature.
5. Use a persistent foreground-service notification while microphone listening is active. The notification must clearly state that JOKO is listening and provide a stop action.
6. Keep the feature opt-in. Do not automatically start microphone listening on app launch.
7. Handle permission denial, microphone contention, service shutdown, and audio errors without crashing.
8. Never store or upload raw microphone audio by default.

## Phase 2 — On-device phrase detection

1. Select a supported on-device wake-word engine/model that can be licensed and packaged for Android.
2. Verify that the chosen model can be trained/configured for the Indonesian phrase "Hai JOKO". Do not assume a generic speech recognizer is a wake-word detector.
3. Run detection locally. Send audio to the AI chat endpoint only after a confirmed wake phrase and an explicit user interaction policy.
4. Add cooldown/debounce and a short listening window after detection to avoid repeated triggers.
5. Stop or pause listening when the user disables it, permission is revoked, the service is stopped, or the microphone becomes unavailable.
6. Test battery use and microphone behavior on the actual Poco F7 / HyperOS device.

## Phase 3 — Connect wake word to JOKO

- LISTENING -> CharacterState.LISTENING
- DETECTED -> CharacterState.HAPPY briefly, then open the command capture window
- THINKING -> CharacterState.THINKING while the reply is prepared
- SPEAKING -> CharacterState.SPEAKING while TTS plays
- Return to IDLE when the interaction ends

## Important Android/HyperOS limitations

- Android and HyperOS can restrict background services and microphone access.
- A foreground service and persistent notification are required for a user-visible listening session, but they do not guarantee uninterrupted operation after force-stop, reboot, battery restrictions, or OS termination.
- Do not claim "always listening" until it has been tested on the target phone and the platform's current rules are satisfied.
- Avoid hidden recording, silent microphone use, or attempts to bypass operating-system privacy indicators.

## Acceptance checklist

- [ ] App builds with the existing SDK/toolchain.
- [ ] Wake word is OFF by default.
- [ ] User can grant or deny microphone permission.
- [ ] Listening state is visible in the app and notification.
- [ ] Stop action immediately stops microphone use.
- [ ] Wake phrase is detected locally without uploading ambient audio.
- [ ] False triggers and repeated triggers are measured.
- [ ] Battery impact is tested on Poco F7 / HyperOS.
- [ ] Chat/TTS continue to work when wake-word mode is disabled.
