# JOKO AI — Android project

Android package: `com.pamungkas.jokoai`  
Version: `0.2`  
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
- OpenAI Chat Completions integration using `gpt-4o-mini`.
- Indonesian speech recognition and Android text-to-speech.
- Voice and chat visibility toggles.
- Local chat-history persistence.
- Draggable floating character overlay with an on-screen close control and notification stop action.
- More useful API/network error messages and request-state handling.

## First run

Open **Pengaturan**, enter your OpenAI API key, and save. The key is stored in the app's private SharedPreferences on the device. Chat requests are sent to OpenAI over HTTPS. API usage may incur charges. Speech recognition availability and TTS voices depend on the Android device and installed language packs.

## Security and release notes

This is a more complete local prototype, not a production-hardened public release. A key stored on a user's device can be extracted from a compromised device or modified app. For public distribution, put the OpenAI key behind an authenticated backend, add rate limits and abuse controls, and avoid shipping a shared secret in the APK. Do not commit personal API keys to source control.

The project has not been tested on every device or Android skin. Verify overlay permission, microphone permission, speech recognition, and TTS on the target phone. The floating companion requires the user to grant **Display over other apps** permission.


## POCO F7
See [README-POCO-F7.md](README-POCO-F7.md) for the HyperOS 2.0.204.0 setup guide and build notes.
