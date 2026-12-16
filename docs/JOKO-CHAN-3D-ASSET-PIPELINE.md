# JOKO-CHAN 3D Asset Pipeline

## Decision

The previously approved JOKO-CHAN reference image is the canonical visual source. Do not redesign or substitute the character. Preserve the long dark-purple hair, large violet eyes, black/purple futuristic outfit, cyan-violet light accents, cat-ear headphones/hood, and small floating robotic-cat companion.

## Goal

Produce a lightweight, animated 3D companion that can be rendered inside the JOKO AI Android app on the Poco F7. The owner does not need to operate Blender; modeling and asset preparation are treated as production tasks.

## Asset delivery

Preferred runtime format: binary glTF (.glb).

Expected deliverables:
- joko_chan.glb — main character, materials, armature, and animation clips.
- joko_robot_cat.glb — companion robot, unless it is safely integrated into the main scene.
- preview.png — neutral front/three-quarter preview.
- asset-manifest.json — version, units, origin, scale, animation names, texture sizes, and licensing/provenance notes.

Do not check in placeholder files with a .glb extension. Only commit actual validated binary assets.

## Modeling requirements

- Stylized 3D chibi proportions matching the approved reference.
- Readable silhouette at phone-screen size.
- Keep face, eyes, hair, headphones, outfit, and emissive accents visually consistent.
- Separate hair and accessories where needed for animation.
- Keep the robot cat visually distinct and small enough to float near the character without obscuring the face.

## Rigging and animation

Required clips:
- Idle: subtle breathing and gentle floating.
- Blink: natural occasional blink.
- Speak: subtle mouth/jaw movement and small expressive motion.
- Listen: attentive head/ear movement.
- Wake reaction: brief friendly reaction when “Hai JOKO” is detected.

Animations should be loop-safe where appropriate, modest in amplitude, and not distract from text or controls. Facial animation must degrade gracefully if the chosen runtime cannot support the preferred facial rig.

## Performance budget

Initial targets (to be measured on device, not assumed):
- Prefer one draw-call-efficient character mesh/material setup where practical.
- Use compressed, appropriately sized textures.
- Avoid unnecessarily dense geometry and expensive transparent layers.
- Keep the companion robot optional so lower-performance modes can hide it.
- Provide a reduced-effects mode (disable secondary motion/emissive pulses).
- Validate frame pacing, memory use, thermal behavior, and battery impact on the Poco F7.

## Android integration

1. Validate the GLB in a desktop glTF viewer and run structural checks.
2. Add a dedicated asset directory and manifest to the Android app.
3. Integrate through a maintained Android-compatible glTF renderer (candidate: Filament), behind a small renderer abstraction.
4. Keep 3D rendering independent from wake-word capture, chat networking, and TTS.
5. Provide lifecycle handling for pause/resume, surface recreation, and app backgrounding.
6. Add a static fallback image if renderer initialization or asset loading fails.

## Acceptance checklist

- [ ] Approved reference is used as the canonical design.
- [ ] Real GLB assets exist; no placeholders.
- [ ] GLB opens without errors and includes expected materials and skeleton.
- [ ] Required animation clips are present and named consistently.
- [ ] Character and robot-cat scale/origin are correct.
- [ ] Android renderer loads the assets on a test build.
- [ ] Poco F7 device test confirms stable rendering and acceptable performance.
- [ ] Reduced-effects and static fallback paths work.
- [ ] Asset licenses and any third-party source material are documented.

## Current status

This document defines the production and integration pipeline. It does not mean the model has already been modeled, rigged, exported, or tested. Those remain pending until real assets and device-test evidence are available.
