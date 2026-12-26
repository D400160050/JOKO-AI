# JOKO-CHAN v83 — Hair Refinement

## Reference direction
Use the user-provided reference image from 2026-12-25 as the hair-quality target:
- long, airy, flowing twin-tail silhouette;
- layered strands with readable separation and soft curves;
- a clean, softly shaped fringe;
- delicate face-framing locks;
- luminous lavender highlights while preserving JOKO-CHAN's established dark-purple identity, violet eyes, futuristic outfit, and cat-ear headphones.

The reference is a quality and silhouette guide, not permission to replace JOKO-CHAN's identity or outfit.

## Source-of-truth decision
The Blender artifact `joko-chan-blender-blockout` from 2026-12-19 was recovered from GitHub Actions run `50500286556`. It is a much earlier procedural blockout (76 bound mesh parts and basic rig/actions), not the editable source of the validated v82 asset. Its bundled QA note explicitly says blockout only and release export blocked pending production skinning and review.

Therefore:
- Keep that historical `.blend` as an archival blockout; do not use it as the v83 production base.
- Use `joko-chan-stage1-form-v82-face-frame-hugging.glb` as the current visual/animation source of truth.
- `tools/3d/import_v82_for_v83.py` creates an editable Blender baseline from the v82 GLB without modifying imported mesh geometry, skin weights, materials, rigs, or animation clips. Run it with Blender 4.2+ and pass `--glb` and `--out` after `--`.
- The importer is a preparation step, not the v83 hair refinement itself.

## v82 audit findings
- The GLB reloads independently and contains 7 animation clips.
- Front CPU-skinned preview shows a visibly uneven/scalloped fringe edge and overlapping thin strand geometry around the forehead.
- Side preview shows dense, block-like rear hair masses and some narrow protruding strand shapes.
- The current model has 0 embedded image textures; its 30 materials are PBR base-color materials.
- Existing skin weights and all authored animation clips must be preserved unless a separately reviewed fix is required.

## v83 scope
1. Reshape the fringe into a clean, intentional silhouette; remove accidental spikes and visible gaps.
2. Rework face-framing locks so they follow the cheek/temple contour without intersecting the face, eyes, ears, or headphones.
3. Improve rear hair layering: separate the silhouette into broad flowing locks with finer secondary strands. Avoid a solid block or excessive thin spikes.
4. Establish smooth curvature and consistent thickness from root to tip; taper tips naturally.
5. Preserve dark-purple base color and add restrained lavender/cyan highlight response only if supported by the material pipeline.
6. Keep the twin-tail/long-hair flow readable from front, three-quarter, side, and back views.
7. Preserve rigging and animation compatibility. Do not apply unreviewed destructive mesh edits.

## Acceptance checks
- Inspect front, three-quarter, side, and back views at both full-body and face close-up scales.
- No hair/skin, hair/eye, hair/headphone, or hair/ear intersections in neutral pose.
- Run CPU skinning for Idle_Loop, Blink, Greeting_Wave, Listening_Attention, Speaking, Happy_Expression, and Surprised_Expression.
- Check for clipping, sudden strand jumps, broken normals, and detached locks throughout each clip.
- Reopen the exported GLB independently and compare node, mesh, skin, and animation inventories against v82.
- Test in Filament and on POCO F7 before declaring v83 complete.

## Explicit non-goals
- Do not change Gemini provider, model, endpoint, or API flow.
- Do not redesign JOKO-CHAN's face, outfit, headphones, or companion robot as part of this hair-only revision.
- Do not claim v83 is complete until an updated GLB and validation previews exist.
