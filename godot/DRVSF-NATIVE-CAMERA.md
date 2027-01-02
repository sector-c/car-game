# PS3 native chase camera: recovery pass 2

This supplements DRVSF-CAMERA-RESEARCH.md. The previous V8 camera was an independently authored interpretation of the Lua settings. The new evidence is from the user's own PS3 EBOOT.BIN (SHA-256 8f327eaa82ab5e943cbc6d2d122cbe19d1195dfd3ee6230abb973931fdf44578) and vehicle spool. The executable container was decoded using the public RPCS3 SELF format implementation; the two nonempty loadable segments authenticated correctly and inflated to 16,140,008 and 451,012 bytes. The reconstructed executable is stripped PowerPC64 big endian. One auxiliary non-loadable section's HMAC did not match our check; no reliance is placed on its content. Code and data addresses below are virtual addresses in the authenticated loadable segments. The original executable, key material, disassembly, spool and complete raw data dump are not distributed with this project.

## Native trace and evidence

| Address | Observation |
|---|---|
| 0xCDA57C | Enum table maps Dynamic_Vehicle_Chase to 2; Bumper to 4; Driver_Eye to 7; Bonnet to 9. |
| 0x24DC40 → 0x24DCF0 → 0x24DE30 | Lua newBehaviour handler dispatches chase enum 2 to 0x2083B8. |
| 0x2083B8 → 0x208204 → 0x207C90 | Construction and vehicle-specific initialization, including initial eye/target and FOV state. |
| 0x5AECD0 / 0x5AEF50 | Camera index 0x11 reads position p300..302 and target p303..305 from the vehicle specification. |
| 0x580D9C..0x580E68 | PS3 initialization provides p301=1.05, p302=6.7, p304=.2, p305=-2, p308=60, p309=105 and p311=75. |
| 0x581DA8..0x581E38 | Additional chase camera parameter initialization; p601=1.5, p602=.6, p603=.6. |
| 0xFC14E8 | Global table contains .1, .1, .0328, 1, 0, .3, .2, .2, 15, 4, four .01 entries, 32.5 and 65. Named values match the supplied Lua script; intermediate unnamed entries still need interpretation. |
| 0x2154C0..0x2154E4 | Per-update path calls 0x207900 for the normalized velocity input, 0xAD41C0 for positive/negative catch-up, then 0x2077E0 for the lens angle; result stored at camera +0x1E8. |
| 0x232E90..0x232EF4 | Render-stage code consumes current and previous camera angle, blends them (0x608BC8), then invokes the camera virtual method. |

The vehicle specification parameter accessor (0xAD3D18 + 0xAD3D24) is equivalent to indexing float/raw word pN at vehicle-spec+0x3060+4*N. This maps the chase routine reads directly to the sparse VO3D index. The supplied vehicle spool authenticated all 29,236 blocks. 150 valid base vehicle records contain 192 unique sparse IDs. All omit p308, 309, 311, 602, 603; their defaults are now confirmed in the PS3 executable rather than borrowed from the PC research.

## Recovered lens curve

0x2077E0 is a bounded two-part quadratic easing function, not the V8 linear speed-to-angle recipe. Angles greater than 3 are treated as degrees and converted to radians; final result clamps to the low endpoint and 130 degrees. For the retail defaults, let x be the filtered normalized velocity magnitude (denominator p311=75), q=.6 (p602) and w=.6 (p603):

- u = clamp(x/q, 0, 1)
- v = clamp((x-q)/(1-q), 0, 1)
- FOV in degrees = 60 + 45 × [w × (1-(1-u)^2) + (1-w) × v^2]

An independent local evaluator modeled the individual scalar instructions of this recovered PowerPC routine, including single-precision operations, and compared the equation at 1,001 samples from x=0 to 1. Maximum difference was 0.0000082 degrees. The executable's initialization and update path both invoke this routine. The function is reconstructed; the entire solver is not.

| Input magnitude (candidate m/s) | Recovered FOV angle |
|---:|---:|
| 0 | 60° |
| 10 | 70.667° |
| 20 | 78.667° |
| 30 | 84° |
| 45 | 87° |
| 60 | 91.5° |
| 75 | 105° |

The original normalized input helper 0x207900 denotes a vector magnitude divided by p311, with a zero case. In 0xAD41C0 the two per-update coefficients are state+8 and +12: if the next target is positive relative to current, use the positive coefficient, otherwise the negative one; current becomes current+(target-current)*coefficient. Both are preset .1. There is no second arbitrary exponential smoothing of the lens angle in that recovered chain. The 120-update/sec cadence used in the browser candidate is an assumption; a native update time and exact camera input vector must still be measured. The renderer interpolates previous and current values separately. 

PC independent research [camera measurements](https://github.com/xob0t/driversf-forza/blob/master/research/cockpit.md) identifies its retail camera angle as horizontal, e.g. a 70-degree cockpit angle is 43 degrees vertical at 16:9. PS3 angle-to-projection convention is not independently measured; the comparison implementation deliberately tests the same horizontal interpretation. Three.js expects vertical angles, so convert using 2 atan(tan(hFOV/2)/aspect). The old 60-degree **vertical** V8 stop angle is about 91.5 degrees horizontal at 16:9.

## Vehicle-specific chase data

Instead of V8's size-derived generic 7.6m-back / 2.97m-up Jammer camera, use the same per-car indexes for our original cars as their already approved handling donors. Below are selected values, rounded; not a raw game dump. p301 is eye Y, p302 is rear distance, p304 is target Y, p305 target Z, p600 max speed pullback, p601 speed-sensitive pivot Z. These last two interpretations are corroborated by [PC handling research](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md). p598/599 pivot offsets are also native inputs; the donor's p599 is typically its CoG Y and cancels the model hierarchy's CoG translation. Our ground-anchor models do not apply that hierarchy translation.

| Model | Donor ID | Eye Y | Rear distance | Target Y | Target Z | Speed pullback | Speed pivot |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bubbli | 258 | 1.32 | 5.70 | .54 | -2 | 1 | 1.5 |
| Coyote | 161 | 1.10 | 5.50 | .34 | -2 | 1 | 1.5 |
| 170F Evo. 3 | 159 | 1.04 | 5.40 | .31 | -2 | 1 | 1.5 |
| Arratio | 210 | .98 | 5.10 | .27 | -2 | 1 | 1.5 |
| Sorako R33 | 227 | 1.14 | 5.50 | .40 | -2 | 1 | 1.5 |
| Shellac | 129 | 1.10 | 5.19 | .42 | -2 | 1 | 1.5 |
| Jammer XT | 195 | 1.13 | 5.20 | .36 | -2 | 1 | 1.5 |
| Bullit | 146 | 1.17 | 5.40 | .43 | -2 | 1 | 1.5 |
| VXT | 213 | 1.12 | 5.30 | .30 | -2 | 1 | 1.5 |
| Tabi | 259 | 1.77 | 6.43 | .91 | -2 | 1 | 1.5 |
| Latudis | 217 | .96 | 4.77 | .37 | -1 | 1 | 0 |

Mount adaptation uses eye Y + target Y + 0.30 m from the ground anchor, rear distance + speed pullback, focus at target Y +0.30 and forward target Z; origin and speed-pivot mapping are a browser candidate corroborated by the PC research, not a captured PS3 camera matrix. The same independent collision/terrain, boost envelope and yaw solver from V8 are preserved. The native chase update includes broader vehicle-frame and vector operations in 0x21408x–0x216114; these are not yet reliably reduced to a complete yaw/drift, collision, pitch or roll equation. Exact boost camera offsets/envelope are not yet traced beyond the settings bindings. No claims of complete exact solver or retail viewport parity.

## Driving Lab V9

The experimental **PS3 data chase** is the browser default; **V8 chase** is the previous camera retained as a selectable comparison, and Legacy chase, Driver eye, Bonnet and Bumper remain. Controls C / Select and Q / rear-look are unchanged. The telemetry distinguishes horizontal from vertical FOV. Camera setting affects no handling or boost mechanics. The Godot native demo remains on V8 until the deeper camera reconstruction has been reviewed and ported.

Independent JS test suite validates all eleven mounts, angle samples, recurrence, aspect conversion, boost, release, rear look and collision. The previous V8 checks continue to pass unchanged in the V8 comparison mode, as do model, boost and vehicle-physics tests. Actual browser driving on Jammer XT reached 74 km/h with 79° horizontal FOV and boosted to 86 km/h; V8 comparison selected and switched back successfully, original model loaded. The new camera frames the car far closer than V8. This is an observable improvement in fidelity to recovered parameter geometry, not a claim that it matches original-game feel without reference footage.

Next: follow the full native yaw path around 0x214080–0x216114 and trace the ability camera adapter for boost displacement, before running one controlled original-game camera capture at idle, acceleration, cornering and boost. No need to make repeated game patches.


## Follow-up: native V10 camera
See [Native boost and turn study](DRVSF-NATIVE-BOOST-TURN.md) for the recovered speed/pressure-dependent camera response and turn/drift primitives. Browser V10 includes these findings; the physical boost solver and native Godot implementation are unchanged.

Follow-up: [Native pivot and orbit return](DRVSF-NATIVE-PIVOT.md) confirms the ordinary speed-dependent offset subtracts p600 from the positive rear distance, and a speed pivot shifts the focus rather than translating the entire camera identically.
