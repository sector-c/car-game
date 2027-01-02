# Driver SF native camera study — V10

This pass extends the V9 lens/mount investigation using the owner's supplied PS3 executable and vehicle archive. Only independently written equations, observations and our own implementation are retained here, not the retail executable or assets. V10 is a comparison camera in the browser lab, not a replacement for the driving solver or a claim of exact retail behavior.

## Recovered normal chase boost response

The ability's native setters lead from the Lua parameter table at 0xD2A524 to the nitro object; the fields are maximum distance (+0x2c), sustain distance (+0x30), field of view (+0x34), shake (+0x38), and max pressure (+0x28). The constructor at 0x3BE510 initializes sustain threshold (+0x3c) to 1.0. The start sequence at 0x3EA72C–0x3EA744 passes all six into the camera effect dispatch (0x20FABC). Mode 1 is the normal chase; other camera modes use different coefficients and are not covered here.

At runtime 0x213548 computes the effect. 0x551160 gives actual speed magnitude; 0x55B988 returns the configured top speed (p160 mph multiplied by 0.447019279). 0x5691C0 leads to the current physical pressure at runtime vehicle state +0xac. The pressure input is not the player's boost button or remaining meter fraction.

Let s = speed / configured top speed and p = live boost pressure. The original default ability has max pressure 1.5, sustain threshold 1.0, max distance 3 m, sustain distance 2 m, lens coefficient 20°. The recovered scalar equations are:

- Dtarget = s × (2p if p ≤ 1; otherwise 2 + (3−2)×(p−1)/(1.5−1)).
- Ftarget = clamp(20ps, 0, 30) degrees; the native release flag makes this lens target zero.
- Each native update: distance += 0.01 × (Dtarget − distance).
- Each native update: lens += 0.01 × (Ftarget − lens).

| Relative speed | Sustain p=1 | Peak p=1.5 |
|---|---|---|
| zero | 0 m / 0° | 0 m / 0° |
| 25% | 0.5 m / 5° | 0.75 m / 7.5° |
| 50% | 1 m / 10° | 1.5 m / 15° |
| 100% | 2 m / 20° | 3 m / 30° |

These are targets, not instant displacement. The .01 recurrence reaches half its target after about 69 native updates. Distance has no explicit upper cap when over configured maximum speed; the lens contribution is capped. Native normal camera setup at 0x2342E0–0x23432C supplies .01 rise/fall coefficients and .35 shake multiplier. Shake uses the ability value .05 times .35 and normalized speed; the native random generator and full camera-local displacement are not reproduced exactly.

An independent scalar interpreter of the executable instruction sequence 0x2135FC–0x2136F8 compared against this equation using 10,001 seeded input cases (including release, overspeed and randomized previous values), with maximum absolute discrepancy 2.31e−7 m/rad. The V9 base lens equation was separately checked at 1,001 points.

V10 passes the fictional car profile's own SpeedLimit to this response; the profile may be custom and must not silently reuse an unrelated donor's denominator. Its pressure adapter approximates the known 0.05 s timing parameters and its fixed 120 Hz reference is provisional, not verified native update frequency. Thus the transfer function is recovered, but the runtime pressure and camera timing are not yet fully reconstructed.

## Recovered steering and drift primitives

- 0x207C90 initializes a five-entry position history; 0xAD3E30 appends samples, 0xAD3F10 averages successive displacements. The main update around 0x2145B8–0x21477C checks horizontal displacement against squared threshold .1 and adds .25 times body direction in the low movement branch. This threshold uses native sample displacement units.
- 0x207F7C–0x207FD0 initializes two direction filter states (+0x600/+0x630). 0x214AEC and 0x214E00 call the vector recurrence at 0xAD3B48 using TurnCatchUpRate .0328 from 0xFC14F0, then normalize (0xA59400). This is a vector interpolation, not independent smooth yaw.
- SetDriftCam, Lua handler 0x24E604, stores default .3 in 0xFC14FC. The normal update 0x21531C–0x215468 computes a signed slip angle (arcsine of the lateral projection plus reverse-motion branch), with speed threshold 10 m/s and weight clamp((speed−10)×.05, 0, 1). Thus drift weight fades in between 10 and 30 m/s. Native 0xAD4738 wraps/interpolates the angle state using .25, before an additional frame-dependent weight at 0x215468.
- V10 uses a five-position history, normalized .0328 direction recurrence, and a flat-ground interpretation of the drift offset. The native final 3D contact-frame weight, reverse branch and yaw coordinate convention still need to be traced. Reverse fallback is deliberately conservative. The adaptation is not the complete solver.

Analog orbit's native function around 0x213C90 uses a squared deadzone of .0025 (radius .05); its polar view mapping is not reproduced in this revision.

## Implementation and verification

Browser default: **PS3 native-informed chase**, with V9 data chase, V8 chase and legacy chase retained for direct comparison. Lens and mounts are inherited from V9. Only camera behavior changed; the handling model, vehicle specs and ability meter are unchanged. Native Godot still uses the preceding camera implementation.

Automated checks: check-native-camera-v10.mjs, check-native-camera.mjs, check-camera.mjs, check-boost.mjs, check.mjs, check-models.mjs. All passed, including the eleven original car models, native scalar target samples, zero/slow speed behavior, recurrence, release, reverse, 60/120 Hz comparison, and wall/collision fallback. Browser preview confirmed V9/V10 selection and the original Hontou VXT and Ichini Sorako R33 GLBs loading.

Next investigation: actual physical pressure evolution, native update cadence, final 3D yaw/contact frame and roll, orbit axis mapping, ground/occlusion query and native reference capture. Any differences in driving feel must be isolated from camera changes before modifying physics.


## Follow-up: V11 native reference studies
The physical pressure state machine and final 3D chase assembly now have independent reference implementations and regression tests. See [Native pressure](DRVSF-NATIVE-PRESSURE.md) and [Native orientation](DRVSF-NATIVE-ORIENTATION.md). The live V10 camera and drive-force model have not been changed. Run `node check-native-pressure.mjs` and `node check-native-orientation.mjs` from the browser lab directory.

## Follow-up: native force consumers and ordinary camera pivot
See [PS3 force consumers](DRVSF-NATIVE-FORCE-CONSUMERS.md) and [camera pivot follow-up](DRVSF-NATIVE-PIVOT.md) for the normal governor, downstream thrust and traction applications, precise ordinary mount sign, and remaining uncertainty. The previous contact weighting factor 120 was corrected to .5.
