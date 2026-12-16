# JOKO-CHAN 3D Asset Production Brief

Status: approved visual direction; production model not yet delivered
Target: Android floating companion on POCO F7 / HyperOS
Primary output: `joko_chan.glb`

## Approved visual direction

Use the approved JOKO-CHAN character sheet in the project conversation as the visual guide:
- Cute 3D chibi anime proportions; large head, compact body, short limbs.
- Long dark-purple hair with layered bangs and violet highlights.
- Large violet eyes and a friendly, expressive face.
- Black and deep-purple futuristic outfit with cyan/violet emissive accents.
- Cat-ear headphones/hood with luminous cyan inner details.
- Separate small floating robot-cat companion with a dark glossy shell and cyan face/lighting.

**Important correction:** the final production character must have a clean nose with NO Hansaplast/bandage. Do not reproduce the bandage visible in any interim concept image.

Keep the overall silhouette, palette, face identity, hair, outfit, and accessory language consistent with the approved sheet. Do not redesign the character without approval.

## Deliverables

1. `joko_chan.glb` — rigged humanoid character, PBR materials, embedded animation clips.
2. `joko_robot_cat.glb` — separate rigged/animated companion, or a clearly separable node in the main GLB.
3. `ASSET-CREDITS.md` — creator, source/license, tools, and redistribution rights.
4. `ANIMATION-MAP.md` — exact clip names, durations, looping behavior, and any blendshape names.
5. Optional source project (`.blend`) for future edits.

Do not submit a turntable render, PNG, or unrigged mesh as a replacement for the required GLB.

## Character rig and animation contract

Use a humanoid skeleton compatible with glTF 2.0. Apply transforms, sensible bone names, and a stable root/origin. Include these exact animation clip names:

| Clip | Behavior | Loop |
|---|---|---|
| `idle` | Gentle breathing, subtle sway, occasional blink | Yes |
| `walk` | In-place walk cycle suitable for a floating overlay | Yes |
| `listen` | Attentive pose, slight head tilt | Yes |
| `think` | Small thoughtful gesture and head movement | Yes |
| `speak` | Subtle body/head motion; mouth-ready | Yes |
| `happy` | Cheerful reaction, brief bounce | No / return to idle |
| `sit` | Settled seated pose with subtle breathing | Yes |
| `sleep` | Eyes closed, slow breathing | Yes |
| `wave` | Short friendly greeting | No / return to idle |

Recommended facial controls if supported: `blink_L`, `blink_R`, `mouth_open`, `smile`, `surprised`. Document exact names. If blendshapes are not supplied, the Android app will use a simpler speaking animation.

## Robot-cat behavior

Keep the robot cat as a separate node/asset so it can hover independently:
- `robot_idle`: gentle hover and bob.
- `robot_happy`: quick cheerful bob / eye expression.
- `robot_sleep`: dimmed face and slow hover.
- Avoid complex physics; use lightweight authored animation.

## Mobile performance targets

- glTF 2.0 binary GLB; no external texture paths.
- Prefer one 1K or smaller texture atlas per character where practical.
- Use optimized meshes and reasonable material count; avoid expensive transparency and excessive emissive bloom.
- Target a mobile-friendly polygon budget; keep hair strands as grouped geometry rather than many separate objects.
- Apply transforms and use consistent scale (character approximately 15 cm tall in the agreed chibi scale; app may scale it on screen).
- Include a neutral rest pose and centered origin suitable for an Android overlay.
- Validate that all textures, materials, skeletons, and animation clips survive export and import.

## Validation checklist

- [ ] Nose is clean; no bandage/Hansaplast.
- [ ] Front, side, and back silhouettes match the approved direction.
- [ ] Hair, eyes, outfit, headphones, and cyan/violet accents are consistent.
- [ ] Robot cat is independently addressable.
- [ ] GLB opens in a glTF viewer with no missing textures.
- [ ] All required animation clips are present and named exactly.
- [ ] No mesh tearing or severe clipping during walk, sit, wave, and sleep.
- [ ] File size and rendering cost are suitable for Android.
- [ ] Asset license permits use in this app and any intended distribution.

## Android integration notes

The current app still displays a static PNG in `CompanionService`. The approved production sequence is:
1. Receive and validate the GLB deliverables above.
2. Select and pin a compatible Android glTF renderer version (for example, a Filament-based SceneView release) after checking its current API and min-SDK compatibility.
3. Add a renderer view inside the existing floating overlay while preserving drag and close controls.
4. Map `CharacterState` to the exact animation clip names.
5. Profile memory, frame rate, thermal behavior, and battery use on the POCO F7.

A static character sheet or generated illustration is concept art only; it is not a rigged 3D model and cannot provide the promised animation clips by itself.
