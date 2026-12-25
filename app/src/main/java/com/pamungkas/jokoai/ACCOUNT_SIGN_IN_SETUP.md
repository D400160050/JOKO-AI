# Google Sign-In integration (Android scaffold)

The Android app now has Firebase Authentication and Google Sign-In dependencies plus an isolated helper.

## Required Firebase setup before the feature can run
1. Create/select the Firebase project for JOKO AI.
2. Register Android app package `com.pamungkas.jokoai` and add the SHA-1/SHA-256 signing fingerprints for the build that will be used.
3. Download the matching `google-services.json` into `app/` locally. The Google Services Gradle plugin is declared and applied in the project. Do not commit credentials or service-account private keys; review Firebase client configuration before deciding whether to commit the app config.
4. Enable Google provider in Firebase Authentication.
5. Sync Gradle and ensure the plugin generates the `default_web_client_id` string.
6. Deploy Cloud Functions and enforce server claims plus active-device checks before granting Owner/Shared User features.

## Current limitation
This helper only performs Google-to-Firebase authentication. It does not assign Owner, accept invitations, register devices, or authorize privileged actions. Those must use the trusted Cloud Functions and server-issued claims. The app should not infer Owner status from email text stored locally.
