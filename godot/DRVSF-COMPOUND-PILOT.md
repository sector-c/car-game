# V15 independent 3D compound collision pilot

The browser lab now defaults to **3D compound pilot**, with V14 native material pilot, V12 impulse pilot and legacy push selectable. The 11 original models and generic benchmark profiles keep previous handling, actual speedometer, camera and boost. No original retail meshes or game binaries are distributed.

## Changes from planar V14

- Independent low body, angled front/rear screen and cabin OBBs fitted to each of our own original model GLBs, not copied retail mesh geometry. Four separate wheel cylinders use measured hubs, widths and radii; their positions follow wheel travel and steer. Generic benchmarks use a separately authored fallback. Run `node fit-collider-shapes.mjs` in web/handling-lab to regenerate fits from our models.
- Conservative bound rejects distant pairs; detailed shape pairs choose greatest positive overlap. Box pair SAT uses 15 axes and source-informed face-corner/edge witnesses. Three source fixtures test the actual JS implementation.
- Full 3D response builds a 3×3 effective inverse mass matrix from both point velocities and rotated pitch, yaw and roll inertia. Applies the recovered V14 ordinary impulse law in both tangents and normal. Linear and angular impulses feed vertical velocity and ride pitch/roll rates, not just horizontal speed and yaw.
- Two 120 Hz contact samples within each existing 60 Hz driving update. One eligible contact per vehicle pair/sample; no four-pass planar penetration loop. This is adapted motion, not exact native integration. The source uses contact-before-integration; our 60 Hz driver computes a provisional motion first and corrects remaining substep displacement. A capped deep-overlap safeguard is independent, not part of recovered retail contact law.
- Wheel contacts **use a 24-sided faceted cylinder approximation**, because the source's box–cylinder and cylinder–cylinder curvilinear algorithms are not fully reconstructed. The tyre material is now verified (10), while ordinary body parts are Car (9). Walls use our own concrete barrier geometry and material. No city asset material mapping, articulated joint physics or gameplay-category bias applied yet.
- UI toggle displays the actual pilot detail colliders; impact HUD identifies selected material and part, plus vertical impulse. Strong impact reading is not overwritten by weak resting contacts.

## Validation

`node check-compound-contact.mjs`: source box fixtures, height separation and rotated contact, cylinder proxy checks, deepest compound contact, 3D conservation for coincident witnesses, full inertia response, all eleven original/three generic shapes, rear/offset/wall driving and no-contact boost parity. Rear impact after first contact: 6.248 and 5.096 m/s; offset peak yaw .942 rad/s, peak combined pitch+roll .0487 rad; all 33 wall impacts (11 vehicles at 8,20,40 m/s) hit without crossing the lab barrier. All values describe this candidate, not measured retail. Browser UI rear, offset, wall and V14 comparison verified; shape overlay rendered. Existing model, camera, boost, speed, V12 and V14 tests pass.

Research references: DRVSF-NATIVE-CONTACT-GEOMETRY.md, DRVSF-NATIVE-COLLISION-MATERIALS.md, DRVSF-NATIVE-SPECIAL-COLLISIONS.md, DRVSF-NATIVE-CYLINDER-CONTACTS.md (2,300 instruction-level primitive tests, four complete pair types), DRVSF-NATIVE-ARTICULATION.md (120 Hz scheduler, joint limits, spatial inertia). The live comparison is still an independent test pilot; matched retail capture and exact cylinder, scene/terrain and controlled collision classes remain next targets.
