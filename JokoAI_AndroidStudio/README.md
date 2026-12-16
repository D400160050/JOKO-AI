# JOKO AI – Android starter project

Starter source project (not a prebuilt APK). Android package: `com.pamungkas.jokoai`.

## Build with Codemagic
1. Upload the contents of this project folder to the root of your GitHub repository (not the ZIP itself).
2. Ensure `codemagic.yaml` is at repository root.
3. In Codemagic, add/select this repository and start the `JOKO AI Android APK` workflow.
4. Download the APK from the build artifacts after a successful build.

The workflow attempts to generate the Gradle wrapper using the Gradle installation on the build machine if `gradlew` is absent. If the build image does not provide the `gradle` command, the workflow will stop and the wrapper must be generated in Android Studio or another Gradle environment.

## Prototype features
- JOKO-CHAN character image and basic chat interface.
- OpenAI Chat Completions API (`gpt-4o-mini`).
- Manual speech recognition and Android text-to-speech.
- Voice/text mode toggles.
- Basic floating character overlay service.

## Not implemented / limitations
- Always-on “Hey Joko” wake word.
- Real rigged 3D character animation.
- Secure production backend for API keys and chat synchronization.
- Full device testing on Poco F7 / HyperOS.

## API key safety
Do not commit a real OpenAI API key to GitHub. The prototype stores the key locally in app preferences; this is not suitable for a production release. API usage may incur separate charges.
