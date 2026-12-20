# JOKO-CHAN Android Renderer Integration Plan

Status: integration specification only. This document does not claim that a production 3D renderer or a fully rigged character is already integrated.

## Current verified project state

- The floating companion is currently an Android `ImageView` using `R.drawable.joko_character`.
- `CompanionService` owns the floating overlay and its drag behavior.
- `CharacterState.kt` already defines UI-independent states.
- The prototype GLB v0.4 is a node-transform animated blockout, not a production skeletal rig: it has no glTF skins and no morph targets.
- The Android app does not currently package a GLB asset or load one at runtime.

## Target architecture

Keep the overlay service independent from the rendering implementation. Introduce a small renderer boundary so the existing image fallback continues to work until a validated GLB and renderer are available.

Suggested components:

1. `CharacterRenderer` interface
   - `attach(container)`
   - `setState(CharacterState)`
   - `setSpeakingLevel(level)` (optional, normalized 0.0–1.0)
   - `onPause()`, `onResume()`, `dispose()`
2. `ImageCharacterRenderer`
   - Current safe fallback using the existing PNG.
   - Maps states to subtle view-level effects only; no false claim of 3D.
3. `GlbCharacterRenderer` (future)
   - Created only after selecting and pinning a maintained Android glTF runtime.
   - Loads a versioned GLB from app assets.
   - Validates required node/clip names before enabling 3D mode.
   - Falls back to `ImageCharacterRenderer` if loading fails.

## State-to-animation mapping

The current prototype contains these exact animation clip names: `Idle`, `Blink`, `Speak`, and `Listen`.

| App state | Prototype clip | Runtime behavior |
|---|---|---|
| IDLE | Idle | Loop while waiting |
| LISTENING | Listen | Loop while microphone capture is active |
| THINKING | Idle | Use idle until a dedicated Think clip exists |
| SPEAKING | Speak | Play/loop while TTS is speaking |
| HAPPY | Speak | Temporary fallback only; add a dedicated expression clip later |
| WALKING | Idle | Unsupported; do not pretend a walk animation exists |
| SITTING | Idle | Unsupported; do not pretend a sit animation exists |
| SLEEPING | Idle | Unsupported; do not pretend a sleep animation exists |

Blink should be scheduled by the renderer while idle/listening, not by restarting the full-body Idle clip. Avoid running Blink and another clip on the same animated node unless the runtime supports safe animation blending.

## GLB acceptance gate

Do not switch the Android app to 3D mode until all checks pass:

- GLB opens in at least two independent glTF viewers.
- Required nodes and clips are present and named consistently.
- Character proportions, face, hair, cat-ear headphones, outfit accents, and robot-cat match the approved JOKO-CHAN design sheet.
- Animation playback has been visually checked; structural JSON inspection alone is insufficient.
- If facial deformation is required, the asset has real morph targets or a documented equivalent. The current v0.4 file has neither.
- File size, texture dimensions, draw calls, and memory use are measured on a representative Android device.
- Renderer lifecycle is tested through overlay attach/detach, app background/foreground, screen rotation if supported, and service shutdown.

## Android lifecycle and privacy

- Keep the microphone and character renderer as separate responsibilities.
- The floating character must not silently start microphone capture.
- Wake-word listening requires explicit user opt-in, visible foreground notification, clear pause/stop controls, and runtime microphone permission.
- Do not upload or retain raw microphone audio for local wake-word detection.
- A force-stop, reboot, permission revocation, or OS process termination may stop the companion; never promise uninterrupted operation in those cases.

## Next implementation sequence

1. Choose and pin a maintained Android glTF renderer only after checking current Android compatibility, license, API, and maintenance status.
2. Add a renderer interface and preserve the PNG fallback.
3. Package a validated GLB in app assets and add a startup validation path.
4. Wire `CharacterStateController` to the renderer on the main thread.
5. Add state transitions from listening, thinking, and TTS events.
6. Run a real device test on the Poco F7 and record frame rate, memory, battery impact, and lifecycle behavior.

## Explicit non-goals for this stage

- No fabricated skeletal rig or morph-target claim.
- No automatic conversion of the current blockout into a professional character.
- No microphone activation as a side effect of opening or displaying the floating character.
- No change to the existing image fallback until a real device-tested renderer is ready.
