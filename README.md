# JOKO AI — Android project

Android package: `com.pamungkas.jokoai`  
Version: `0.6.0-gemini-3.5-flash-lite`  
Minimum Android: 8.0 (API 26)

## Open and build

1. Extract this folder and open `JokoAI_AndroidStudio` in Android Studio.
2. Install Android SDK Platform 35 and use JDK 17.
3. Allow Gradle to sync. On first command-line build, `gradlew` downloads Gradle 8.9 if a system Gradle or official wrapper JAR is not available.
4. Build with **Build > Build Bundle(s) / APK(s) > Build APK(s)**, or run `./gradlew assembleDebug` (Windows: `gradlew.bat assembleDebug`).
5. Debug APK output: `app/build/outputs/apk/debug/app-debug.apk`.

The Codemagic workflow in `codemagic.yaml` builds the same debug APK.

## Features

- Original JOKO-CHAN character and purple chat interface.
- Gemini API integration using `gemini-3.5-flash-lite` with server-sent event (SSE) response parsing.
- Indonesian speech recognition and Android text-to-speech.
- Voice and chat visibility toggles.
- Local chat-history persistence.
- Draggable floating character overlay with an on-screen close control and notification stop action.
- More useful API/network error messages and request-state handling.

## First run

Open **Pengaturan**, enter your Gemini API key, and save. The key is encrypted with AES-GCM using Android Keystore. Chat requests are sent to Google's Gemini API over HTTPS. API usage and model availability depend on your Google AI project. Speech recognition availability and TTS voices depend on the Android device and installed language packs.

## Security and release notes

This is a more complete local prototype, not a production-hardened public release. A key stored on a user's device can still be exposed on a compromised device or modified app, even when encrypted at rest. For public distribution, put the OpenAI key behind an authenticated backend, add rate limits and abuse controls, and avoid shipping a shared secret in the APK. Do not commit personal API keys to source control.

The project has not been tested on every device or Android skin. Verify overlay permission, microphone permission, speech recognition, and TTS on the target phone. The floating companion requires the user to grant **Display over other apps** permission.


## POCO F7
See [README-POCO-F7.md](README-POCO-F7.md) for the HyperOS 2.0.204.0 setup guide and build notes.


## Gemini + JOKO-CHAN 3D

- Chat model: `gemini-3.5-flash-lite`.
- Gemini API key is entered by the user in Settings and encrypted locally with Android Keystore.
- The Filament preview can load a bundled GLB from `app/src/main/assets/models/` or let the user select a GLB file.
- Include a validated, rigged JOKO-CHAN GLB in that assets folder before treating first-launch 3D rendering as complete.
- A successful CI build does not replace runtime validation on POCO F7 / HyperOS.
