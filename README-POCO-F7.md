# JOKO AI v0.3 — POCO F7 / HyperOS 2.0.204.0

This source package is tuned for personal sideloading on the POCO F7. It is not a device firmware modification and cannot override HyperOS battery or memory management.

## Recommended handset settings

1. Install the debug/release APK and open JOKO AI once.
2. Grant **Display over other apps** when asked before starting the floating character.
3. In HyperOS, look for **Settings > Apps > Permissions > Background autostart** and enable JOKO AI if that page is present.
4. Open **Settings > Apps > Manage apps > JOKO AI > Battery saver** and choose **No restrictions** if available.
5. In Recents, lock the JOKO AI card if your launcher offers the lock control.
6. Keep the persistent JOKO notification enabled. Use its **Hentikan** action to stop the companion cleanly.

HyperOS menu labels can vary by region/build. Xiaomi's HyperOS 2 user guide documents Background autostart under Settings > Apps > Background autostart. Xiaomi also notes that POCO F7 can remove background apps under memory pressure, so no app-side change can guarantee that Android will never stop the process.

## Build

- Android Studio with JDK 17
- Android SDK Platform 35
- Gradle 8.9 (wrapper distribution configured in `gradle/wrapper/gradle-wrapper.properties`)
- Windows: `gradlew.bat assembleDebug`
- macOS/Linux: `./gradlew assembleDebug`

Output: `app/build/outputs/apk/debug/app-debug.apk`

The repository does not include `gradle-wrapper.jar`; if the wrapper reports that it is missing, open the project in Android Studio and use its Gradle sync/download, or regenerate the wrapper with Gradle 8.9 (`gradle wrapper --gradle-version 8.9`).

## Security note

The OpenAI API key is encrypted at rest with Android Keystore on this device. This is safer than plaintext preferences, but a key embedded in a client app is still extractable by a determined device owner or through a compromised device. For public distribution, route API requests through a backend and keep the provider key server-side.

`targetSdk 33` is retained for this personal prototype's current permission flow. Review and update target SDK, foreground-service declarations, and Play policy requirements before publishing to Google Play.


### v0.3.1 build fix
- Fixed the API-key settings dialog context reference in `MainActivity.kt`: use `this@MainActivity` instead of the dialog-local `this` when reading the encrypted API key.
