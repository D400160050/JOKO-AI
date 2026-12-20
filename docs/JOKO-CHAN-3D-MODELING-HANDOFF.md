# JOKO-CHAN 3D Modeling Handoff Brief

## Canonical source

Use the approved Library reference image named **Lembar Desain JOKO-CHAN Neon Ungu.png** as the visual source of truth. It contains the character turnaround, facial expression grid, action-pose references, and robot-cat companion. Do not reinterpret the design into a different character.

## Character identity and visual features

- Chibi anime virtual-assistant companion; preserve the reference's proportions and friendly expression.
- Long dark-purple hair with lighter purple highlights.
- Large violet eyes; clean face with no nose bandage.
- Glowing cat-ear headphones.
- Black and purple futuristic cyber outfit with cyan accents, triangle chest emblem, pleated skirt, tech accessories, and futuristic boots as shown in the reference.
- Neon purple/cyan lighting accents; keep emissive details controlled for mobile rendering.
- Separate floating robotic-cat companion: dark rounded/orb-like body, cat ears, cyan expressive face, small floating appendages, and subtle hover ring/effect.

## Required geometry views

The final asset should match the reference turnaround:
- Front neutral view.
- Side profile.
- Back view, including hair and rear outfit/headphone details.

Do not invent hidden design details that are not visible in the reference; resolve them conservatively and consistently.

## Expressions and poses

Use the reference expression panel as the guide for normal/friendly, happy, surprised, sad, angry, and shy/b bashful expressions.

Use the reference pose panel as guidance for idle, walking, thinking, speaking, sitting, and sleeping. For the first Android release, prioritize idle, speaking, listening/attentive, and wake-reaction clips; other poses can be added later.

## Rig and animation deliverables

- Humanoid/chibi armature with clean deformation around shoulders, elbows, hips, knees, and neck.
- Facial controls or blend shapes for blink and mouth movement.
- Hair and headphone secondary motion kept subtle.
- Robot cat has its own simple hover and expression controls.
- Animation clips exported with stable names: Idle, Blink, Speak, Listen, WakeReaction.
- Avoid large looping movements that distract from assistant text or controls.

## Technical export

- Main character: joko_chan.glb.
- Companion: joko_robot_cat.glb or an integrated node hierarchy in the main GLB.
- Include materials and embedded textures; no external file dependencies.
- Use meters and a documented origin/forward axis.
- Include a preview render and a manifest listing clip names, texture dimensions, triangle counts, and license/provenance.
- Validate in a glTF viewer before delivery.

## Mobile constraints

Treat Poco F7 as the target device, but measure rather than assume performance:
- Use efficient geometry and materials.
- Compress textures and avoid oversized maps.
- Keep transparency and real-time shadows limited.
- Allow the robot-cat and emissive effects to be disabled independently.
- Deliver a lower-effects setting and a static fallback image.

## Handoff boundary

The owner does not need to operate Blender. The modeler/asset-production step must deliver validated GLB files and previews. Android integration begins only after real GLB files are delivered; do not create fake GLB placeholders or label a concept image as a 3D model.

## Acceptance criteria

A delivery is accepted only when:
1. The model visibly matches the canonical sheet from front, side, and back.
2. The robot cat is included and separately controllable.
3. The five priority animation clips exist and play correctly.
4. The GLB opens in a glTF viewer without errors.
5. The manifest and license/provenance are included.
6. The assets load in a test Android build and are checked on the Poco F7.
