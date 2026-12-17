# Blender asset production workflow

This folder contains the first procedural blockout stage for JOKO-CHAN.
The blockout is a proportion/layout aid, not the final approved character model.

## Requirements
- Blender 4.x with the glTF 2.0 exporter enabled.
- Run the script from Blender's scripting workspace or:
  `blender --background --python tools/blender/build_joko_blockout.py`

## Output
The script creates a Blender scene with:
- Chibi-proportion character forms and purple/cyan material placeholders.
- Cat-ear headphone silhouette.
- Separate floating robot-cat blockout.
- A simple armature scaffold for later production rigging.

It intentionally does not claim finished facial topology, hair grooming, clothing detail,
deformation weights, facial blendshapes, or production animation clips.

## Next artist/modeling pass
1. Replace primitive forms with clean retopologized meshes.
2. Model the face, layered hair, headphone details, outfit panels, boots, and robot-cat shell to match the approved turnaround.
3. Add proper deformation weights and facial controls.
4. Author the named animation clips in the asset brief.
5. Export self-contained GLB files and run `tools/validate_joko_glb.py`.

Do not commit exported GLB assets until they have been visually reviewed and structurally validated.
