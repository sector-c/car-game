# Handling Lab (browser)
This is the stand-alone browser test area for the independent Driver SF-inspired candidate, not a Godot Web export or the original Driver physics. It uses the same candidate equations and the existing Sega Rally JS handling and collision adapter. Race mode remains unchanged.

From this folder:

```sh
npm install
npm run setup
python build-models.py   # Blender with NumPy and Pillow, or Python with bpy, NumPy and Pillow
npm test
node check-models.mjs
node check-boost.mjs
python -m http.server --directory dist 8000
```

Open http://localhost:8000. W/S/A/D drive, Space handbrake, T cycles V2, V1 and Sega Rally, 1/2/3 select AWD/RWD/FWD, F switches assists, V reverse (at rest), E / R1 boosts in DRVSF modes, R resets. Ability size and recharge have independent upgrade selectors. Surface selection spawns on five surfaces. The eleven original Carkit GLBs are built from this repository’s vehicle specs by build-models.py and served from dist/models under their canonical manufacturer/model filename stems (the catalog preserves the stable handling keys); the deployed Site includes these generated files. Selecting a roster vehicle binds its matching Driver SF-inspired handling profile and animates its native wheel hubs. The three generic buttons remain benchmark-only placeholder vehicles. No Driver assets are bundled. The ten-second acceleration results for all three profiles match native C# within 0.15 km/h; browser launch, braking, steering, reverse, airborne and baseline checks pass. The site is a simplified scene adapter, not a direct export of the Godot demo.

## Dynamic camera
Use C (controller Select) to switch views; hold Q or click the right stick to look back. Right stick also orbits in chase. The reduce-shake checkbox does not alter boost. Run node check-camera.mjs to test camera math separately. The native Godot demo uses the same independent camera constants (see godot/DRVSF-CAMERA-RESEARCH.md).


V9: PS3 data chase (default) uses the recovered nonlinear lens curve/recurrence and donor-specific mounts. V8 chase remains selectable; yaw, terrain and boost envelope are still independent candidates. Run `node check-native-camera.mjs` in addition to the V8 checks. See [PS3 native camera recovery](../../godot/DRVSF-NATIVE-CAMERA.md) for evidence and limits.


V10: PS3 native-informed chase (default) adds the recovered speed/pressure-dependent boost transfer function, five-position direction recurrence, and a flat-ground drift adaptation. V9/V8 remain selectable; physics unchanged. Run `node check-native-camera-v10.mjs`. See [native boost and turn study](../../godot/DRVSF-NATIVE-BOOST-TURN.md).


## Follow-up: V11 native reference studies
The physical pressure state machine and final 3D chase assembly now have independent reference implementations and regression tests. See [Native pressure](../../godot/DRVSF-NATIVE-PRESSURE.md) and [Native orientation](../../godot/DRVSF-NATIVE-ORIENTATION.md). The live V10 camera and drive-force model have not been changed. Run `node check-native-pressure.mjs` and `node check-native-orientation.mjs` from the browser lab directory.

## Native follow-up and sharper livery viewing
Standalone reference checks: `node check-native-force-reference.mjs`, `node check-native-pivot-reference.mjs`. See [Force consumers](../../godot/DRVSF-NATIVE-FORCE-CONSUMERS.md) and [Chase pivot](../../godot/DRVSF-NATIVE-PIVOT.md). These changes do not replace the live solver. The browser now requests up to 16x anisotropic filtering for car livery maps; it preserves the source atlas files. Run `node check-texture-filter.mjs` after setup.

## V12 collision comparison
DRVSF modes default to a native-informed planar point-impulse pilot; Legacy push remains selectable, alongside free drive and controlled rear/offset/wall scenarios. Vehicle momentum and off-center yaw response use model dimensions and donor mass/inertia. The earlier boost and camera paths are unchanged. Run `node check-collision-pilot.mjs` and `node check-native-collision-reference.mjs`. See [native collision evidence and pilot limitations](../../godot/DRVSF-NATIVE-COLLISION.md) and [separate gameplay damage research](../../godot/DRVSF-NATIVE-COLLISION-DAMAGE.md).

## V13 world-speed policy
Powertrain limited is the default for DRVSF. The previously forced arcade speed governor is now an optional comparison switch; true km/h HUD, engine redline, boost, tires and gearing remain unchanged. The runway is 4.1 km long. Run `node check-speed-policy.mjs`. See the [speed-policy results and remaining calibration](../../godot/DRVSF-SPEED-POLICY.md).


## V14 native collision materials and constraint solve
The new Native material pilot uses recovered ordinary contact-matrix impulse equations and source material combinations in our planar browser adapter. V12 impulse and Legacy push remain selectable. Run `node check-native-contact-solver.mjs` and `node check-native-contact-adapter.mjs`. See [evidence and limits](../../godot/DRVSF-NATIVE-CONSTRAINTS.md).

## V15 3D compound pilot
New default: fitted collision shapes from our own GLBs, 3D box contact, wheel cylinder proxies, rotated inertia matrix, pitch/roll response and 120 Hz collision samples. V14 and V12 remain selectable. Use Show 3D collision shapes and comparison scenarios; run `node check-compound-contact.mjs`. [Pilot design, verification and outstanding retail gaps](../../godot/DRVSF-COMPOUND-PILOT.md).

## V16 curved contacts and articulated joint bench
Reconstructed all six ordinary primitive pair algorithms, with 4,700 source-instruction comparisons. Native curved contacts are the new default; V15 faceted cylinders and earlier planar modes remain selectable. The separate `dist/articulation.html` demonstrates the source-informed coupled joint solver and link impulse response. Run `node check-native-curved-contact.mjs`, `node check-compound-contact.mjs --curved`, and `node check-articulated-impulse.mjs`. See [curved solver](../../godot/DRVSF-NATIVE-CURVED-SOLVER.md) and [articulated solver](../../godot/DRVSF-NATIVE-ARTICULATED-SOLVER.md). Actual Carkit detachable-part frames and geometry are future model upgrades.


## V17 native-informed suspension comparison
The default V17 ride uses recovered spring/damper law, linear impulse gain and donor-specific visual wheel bounds. V16 remains selectable. The exact 25 Hz scheduler and full contact vector reference are independently tested; the live adapter distributes impulses over 240 Hz substeps. Run `node check-native-suspension.mjs`, `node check-native-ride-pilot.mjs`, and `node check-compound-contact.mjs --curved --ride`. See [native suspension evidence and limits](../../godot/DRVSF-NATIVE-SUSPENSION.md).


## V18 coupled native-informed vehicle job

The default DRVSF comparison now selects V18. V17 and V16 remain selectable in Physics Comparison. The new mode combines the recovered ordinary gearbox, clutch, differential, steering, pressure, contact history, tire, spring, load redistribution and ancillary force equations with a 25 Hz vehicle job and a 120 Hz 3D rigid-body update. The native physical mass uses the source constructor's 1.732925534 conversion; the matching linear impulse scale cancels, while angular momentum is updated using the source inertia. The speedometer remains true km/h, and the source speed governor is optional.

The world, model dimensions, terrain witness generation and cross-car collision adapter remain our independent implementation. The native ground-plane contact adapter handles chassis bottoming/landing; it is not the retail map collision engine. Native mode's F switch selects the traced alternate direct-steer branch. The explicit reverse toggle is the lab input policy, not a forced change to the recovered native automatic reverse logic.

Run from this folder:

```sh
node check-native-coupled-boundaries.mjs
node check-native-ancillary.mjs
node check-native-coupled.mjs
```

See [V18 native coupling research](../../godot/DRVSF-NATIVE-COUPLED-VEHICLE.md).

The V18 speed-policy regression tests equal nonbinding boost/speed, a synthetic 20 m/s binding cap (148.0 km/h unrestricted vs 72.0 capped), and true-speed distance consistency.
