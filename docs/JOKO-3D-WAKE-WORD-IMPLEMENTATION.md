# JOKO AI: 3D Companion and Wake-Word Implementation

Status: implementation foundation  
Target device: POCO F7 / Android  
Product decisions:
- Character: 3D chibi JOKO-CHAN.
- Interaction: voice-first; spoken answer plus visible text.
- Wake phrase: "Hai JOKO".
- Companion: draggable floating character overlay.

## Existing project baseline

The current app already has:
- Kotlin Android application (package `com.pamungkas.jokoai`).
- A foreground companion service and draggable overlay.
- OpenAI Chat Completions integration.
- Android speech recognition and TextToSpeech.
- Encrypted-at-rest API key storage with Android Keystore.
- Codemagic debug APK workflow.

The current floating companion displays `res/drawable/joko_character.png` as a static image. The current microphone interaction is launched from the Activity; there is not yet a continuous local wake-word detector.

## Target architecture

### 1. 3D character runtime
- Replace the static overlay image with a dedicated character renderer.
- Use a rigged 3D model in GLB/glTF format, with named animation clips.
- Required clips: idle, walk, sit, sleep, jump, wave, listen, speak, and happy.
- Drive mouth movement from speech playback amplitude or timed visemes; use a neutral fallback when viseme data is unavailable.
- Keep touch/drag handling and the close control accessible.
- Keep rendering lightweight and pause rendering when the overlay is hidden.

Candidate Android rendering path: SceneView/Filament with a GLB asset. Confirm the library/API version and Android compatibility before adding dependencies.

### 2. Local wake-word detection
- Detect the phrase "Hai JOKO" on-device; do not stream microphone audio continuously to the AI provider.
- Start microphone capture only after the user explicitly enables the feature and grants microphone permission.
- Show a persistent foreground-service notification with a clear listening state and a stop action.
- After wake-word detection, capture a bounded user utterance, run speech-to-text, send only the recognized text to the configured AI endpoint, then speak the answer and display its text.
- Add cooldown, false-trigger handling, and an obvious pause/mute control.
- Evaluate a wake-word engine that supports a custom phrase/model. Do not claim "Hai JOKO" works until its model is supplied and tested on the target device.
- Respect Android foreground-service microphone restrictions and HyperOS battery management. Continuous listening cannot be guaranteed after force-stop, permission revocation, or OS termination.

### 3. Voice response and text
- Reuse the existing AI request and TTS pipeline initially.
- Keep answer text visible in chat/history.
- Add service-safe handoff so wake-word recognition can request a conversation without retaining an Activity reference.
- Add explicit listening, thinking, and speaking states to drive character animations.

### 4. Security
- Do not commit API keys, wake-word access keys, or private model credentials.
- For public distribution, move provider credentials behind an authenticated backend with rate limits.
- Explain microphone use and provide a visible stop/pause control.

## Required character asset

The repository currently contains only a PNG portrait. A real animated 3D character requires a rigged GLB/glTF model. The model should preserve the established JOKO-CHAN design: long dark-purple hair, violet eyes, black/purple futuristic outfit, cyan-violet accents, cat-ear headphones/hood, and floating robot-cat companion.

Required asset delivery:
- `joko_chan.glb` (rigged model)
- animation clips listed above, either embedded in the GLB or delivered as separate files
- optional viseme/blendshape names documented for lip-sync

A generated 2D image is not a substitute for a rigged 3D model.

## Implementation sequence

1. Obtain and validate the rigged GLB and animation clips.
2. Add the 3D renderer to the overlay behind the existing drag/close interaction.
3. Add character state mapping: idle/listening/thinking/speaking/happy.
4. Select and integrate an on-device wake-word engine; obtain/build the custom "Hai JOKO" model.
5. Connect wake-word -> bounded speech capture -> existing AI -> TTS/text.
6. Test permissions, notification controls, screen lock, reboot behavior, battery use, and HyperOS behavior on POCO F7.
7. Build and verify the APK through Codemagic.

## Acceptance checks

- Floating character can be dragged and dismissed.
- 3D model renders with no missing textures and can play idle/walk/sit/jump.
- "Hai JOKO" is detected locally in a quiet room and realistic background noise.
- No AI request is sent before wake-word activation and user utterance capture.
- JOKO responds with both audible speech and visible text.
- User can pause/stop microphone use at any time.
- App clearly reports when Android/HyperOS has stopped background listening.
