# JOKO-CHAN 3D production status

## Current stage: enhanced Blender blockout

The pipeline currently generates a stylized chibi character scaffold, a separate robot-cat companion rig, placeholder facial shape keys, decorative visual-detail meshes, and preview animation actions. New decorative meshes are attached to the corresponding armatures with rigid per-object weights.

## Completed in repository
- Base character and companion blockout scripts.
- Main and robot-cat armature scaffolds.
- Placeholder blink and mouth shape-key controls.
- Idle/listen/speak/wake-reaction and robot idle/happy/sleep action scaffolds.
- Layered hair, headphone arch, outfit panels, cyan/violet trim, face accents, and robot-cat detail pass.
- Detail-binding pass and structural validation checks.
- Blender CI workflow that generates a .blend file, runs structural checks, renders a preview, and uploads review artifacts.

## Not yet production-ready
- The current model is assembled from separate primitive meshes; it is not a sculpted, topology-clean final character.
- Most weights are rigid per-part assignments, not smooth deformation skinning.
- Facial shape keys and expressions need viewport/render review and better facial topology.
- The animation actions are scaffold clips and need visual review and timing refinement.
- Materials are procedural base materials; final UVs, texture maps, and polished shading are not complete.
- The approved user reference image must be compared against front, side, and three-quarter views before sign-off.
- GLB export remains intentionally gated until skinning and review requirements are met.
- No claim of successful import/runtime rendering in the Android app is made.

## Acceptance gates
1. Blender generation and structural validation pass on the current branch.
2. Preview render is visually inspected against the approved reference.
3. Character and robot companion deformations are reviewed through every required clip.
4. Facial blink, mouth-open, and smile controls are visibly checked.
5. GLB exports with expected rigs, actions, and morph targets; re-import it in a clean Blender scene.
6. Android runtime loads and displays the GLB on the target device without missing materials or broken animations.

Do not mark this asset final or remove the export guard until all gates are satisfied.


## Latest CI verification (2026-12-20)

- Commit tested: `b1c923047f9fad01efe6f45d626faf9ae71e2774`.
- Blender generation, structural validation, weight audit, deformation sanity QA, and all three preview renders completed successfully in GitHub Actions.
- The three preview images were generated (front, three-quarter, and side) in workflow run `50586193868`, but GitHub rejected the artifact upload because the Actions storage quota was full. The upload step is configured to continue on error, so the overall job shows success even though no artifact was published. The workflow log reports that storage usage is recalculated every 6-12 hours.
- Therefore the preview has **not** been visually inspected against the approved reference yet. A green render step is not visual sign-off. The latest run's artifact list is empty.
- The GLB export guard remains in place. Do not export or mark the character production-ready until smooth skinning, visual review, animation review, GLB re-import, and Poco F7 runtime testing are complete.

## Next production actions

1. Retrieve the QA preview after Actions artifact storage becomes available, then compare front/side/three-quarter views with the approved reference. Do not treat the upload step's green status as proof that an artifact exists.
2. Correct visible silhouette, hair, face, headphone, outfit, and robot-cat differences based on that review.
3. Replace rigid per-part blockout weights with smooth production skinning and inspect each required animation.
4. Export and validate real GLB assets only after the preceding review gates pass.
