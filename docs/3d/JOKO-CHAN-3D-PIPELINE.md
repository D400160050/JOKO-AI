# JOKO-CHAN 3D Model Pipeline

## Goal
Create a native, optimized 3D companion asset for the Android app. This document is the implementation contract; it does not claim that a model has already been generated.

## Character identity
- Chibi anime girl; long dark-purple hair; large violet eyes.
- Black/purple futuristic outfit with restrained cyan-violet emissive accents.
- Cat-ear headphones/hood.
- Small floating robot-cat companion as a separate object.
- Preserve the established reference design; do not substitute a generic chibi.

## Deliverables
- `joko_chan.glb`: runtime asset for Android.
- `joko_chan.blend`: editable Blender source.
- Front, side, back and three-quarter preview PNGs.
- `validation.json` and a short generation report.

## Geometry and rig requirements
- Separate logical meshes/materials for head, hair, face/eyes, outfit, gloves/hands, boots, headphones, accents and robot-cat.
- Full-body armature with root, pelvis, spine, neck, head, upper/lower arms, hands, thighs, shins and feet; add hair-bone chains and robot-cat root.
- Smooth deform weights at shoulders, elbows, hips and knees. Rigid per-part weights alone are not acceptable for final character animation.
- Facial controls: blink (both eyes and optional independent blink), mouth-open, and at least one happy expression.
- Animation clips: Idle loop, Blink, Greeting/Wave, and Listening/Attention. Keep clips separate and named consistently.
- Keep the companion robot-cat as an independently transformable object.

## Android performance targets
- GLB with embedded textures; use PBR materials.
- Target under 30k triangles for the character excluding the optional companion; hard ceiling 50k total.
- Texture atlas target 1K; use 2K only if visual testing demonstrates a need.
- Avoid unnecessary transparent layers and expensive real-time effects. Emissive accents should be subtle.
- Verify import and playback on Android before replacing the existing image-based companion.

## Build and validation gates
1. Generate the model from the approved reference and explicit geometry design.
2. Export GLB and editable BLEND.
3. Validate GLB structure, mesh/material presence, armature, skin weights, animation clips, bounds and triangle count.
4. Render preview angles and inspect silhouette, face, outfit, hair and headphones against the reference.
5. Run an Android integration test; retain the current 2D fallback until the 3D asset passes.

## Known limitation of the currently evaluated procedural generator
The inspected generic chibi generator is a starting point only: its base character is generic, its rigid part weighting is unsuitable as the final smooth rig, and its built-in clothing/face do not match JOKO-CHAN. It must not be passed off as the finished character. A JOKO-specific generator and proper hair/face/robot-cat geometry are required.

## Status
Specification committed on a feature branch. No GLB/BLEND has been generated or validated yet.
