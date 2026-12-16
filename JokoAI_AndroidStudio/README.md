# JOKO AI – Android Studio starter project

This is a **starter source project**, not a compiled APK.

## Included in this prototype
- Dark purple JOKO-CHAN screen using the supplied character image.
- Text chat UI with OpenAI Chat Completions API (`gpt-4o-mini`).
- Speech-to-text through Android's speech recognizer (manual tap; not wake-word).
- Text-to-speech response.
- Voice and text mode toggles.
- Basic floating character overlay service.

## Not implemented yet
- Always-listening “Hey Joko” wake word.
- Reliable 3D animated model / rig / expressions (the supplied art is a 2D image).
- Character-specific cloned voices; voice selection uses voices installed on the phone.
- Secure production backend for API keys, conversation history sync, robust lifecycle/restart controls.
- Full Android 15/HyperOS device testing.

## Build
Open this folder in Android Studio (recent version), allow Gradle sync, then Build > Build Bundle(s) / APK(s) > Build APK(s).

## Setup
1. Install the APK on your own device.
2. Open Settings in JOKO and enter your OpenAI API key.
3. Enable microphone permission for speech input.
4. Tap “Tampilkan JOKO mengambang” and grant “Display over other apps”.

## Important
The API key entered in this prototype is stored locally in app preferences and is not suitable for a public release. For production, route requests through a private backend. API usage may incur separate charges. The app does not listen for a wake word in the background.
