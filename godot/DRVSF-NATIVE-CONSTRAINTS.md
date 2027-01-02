# PS3 ordinary contact constraints and materials

Source: owner-provided PS3 executable, decoded ELF SHA-256 `9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050`. Addresses below refer to that executable. This study establishes a normal contact path, not every collision mode or runtime trace. It does not include game assets or code dumps.

## Call chain and source separation

The prior [collision study](DRVSF-NATIVE-COLLISION.md) established point impulses and post-impact damping. The ordinary PPU physics path is now traced from the contact dispatcher through 0x630CA8 (direct callers 0x631428, 0x6315F8, 0x633364, 0x633430). It builds a contact record at 0x630858. The basis comes from 0x630530, the body angular velocity from 0x6307A0, and body linear/angular data from the 224-byte body record. At 0x630B38 it forms relative point velocity in the contact frame. Tangents are X/Y, normal Z. Material IDs from the collision data +0x38/+0x3C are passed to the physics-world material callback; the response is stored in packet+0x31C, +0x320, +0x324. The raw separation field is copied from collision data+0x34 to packet+0x318.

0x630E08–0x630E44 subtracts a bounded bias from normal relative velocity before rejecting a positive normal velocity:
```
biasedNormalVelocity = normalVelocity - clamp(25 * separationField, 0, 1.5)
```
Constants 25 and 1.5 are stored at 0x630CA0/0x630CA4. The pilot interprets positive OBB overlap as this field; the signed geometry field must still be confirmed for all contact generators.

The dispatch calls 0x62FC30 with combined materials and two physics actors. It builds a 3×3 contact response matrix from contact lever arms, masses and transformed inverse inertia, with branches for actor classes and compound bodies. 0x63032C–0x630354 checks the determinant against 1e-17 and that the normal diagonal is positive; 0xC03E50 inverts the matrix and 0x62A428 computes the impulse. 0x6303EC onward transforms the resulting impulse back to world basis. 0x62ECB8 is a subsequent class-gated body response/application pathway; e.g. 0x62F094–0x62F0AC and 0x62F378–0x62F38C add velocity and angular-momentum deltas, with separate handling for articulated body type 2. 0x62C618 / 0x62AA18 and later callback dispatch handle additional processing. This is distinct from the damage path documented separately in [collision damage](DRVSF-NATIVE-COLLISION-DAMAGE.md).

## Material combination

The generic world constructor at 0x6386B4 installs descriptor 0xFA9228 → 0xC05750 (fallback coefficients 0.5, 0.5, 1). Game initialization at 0xBDF2CC replaces it through 0x63A688 with descriptor 0xFA8220 → 0x5345D8. The getter reads three floats from a table: ordinary material IDs below 128 index 32-byte rows starting 0xFCD840; IDs 128–185 index the parallel range starting from `0xFCC840 + id*32`, aliasing rows 0–57. Unsupported IDs get friction 0.77, restitution 0.5 and blend 1. At 0x58003C the earlier hook returns 0 in this executable, falling back to the table. The names pointer table at 0xFC3AD8 is indexed by ID by 0x3FA634–0x3FA664 (special negative IDs have other names). Cross-reading the floats and names gives the following examples.

| ID | Material | Restitution | Friction | Tangential blend |
|--:|---|--:|--:|--:|
| 0 | Default | .55 | .84 | 1 |
| 1 | Concrete | .55 | .84 | 1 |
| 5 | Tarmac | .55 | .84 | 1 |
| 9 | Car | .01 | .35 | .5 |
| 10 | Tyre | .8 | .9 | 1 |
| 14 | Metal | .6 | .9 | 1 |
| 18 | Glass | .4 | .3 | 1 |
| 22 | CarRough | .65 | .84 | 1 |
| 23 | CarPanel | .65 | .84 | 1 |
| 26 | CarDead | .01 | .35 | 1 |
| 29 | Kerb_Vertical | .55 | .84 | 1 |

The row's first float corresponds to restitution, second to friction, third to the tangential blend, as verified by their actual use in the solver. Callback writes reorder the first two. At 0x630C04–0x630C44, both callbacks' friction values multiply, both restitution values multiply, and the third values are averaged (literal 0.5). Thus:

| Material pair | Effective restitution | Effective friction | Blend |
|---|--:|--:|--:|
| Car–Car | .0001 | .1225 | .5 |
| Car–Concrete | .0055 | .294 | .75 |
| Car–Metal | .006 | .315 | .75 |

This is not the tire-road grip table or the gameplay damage coefficients. The pair can have very low bounce and less lateral resistance than the prior pilot. Exact assignment of mesh-level contact material IDs on each retail vehicle's individual parts still requires checking collision geometry; `Car` and `Concrete` are intentional, clearly labeled assignments for our own Carkit body and lab walls.

## Recovered single-contact impulse law

Let K be the contact-frame effective response matrix, mapping an impulse to the change of relative point velocity. For ordinary free rigid bodies the usual unmodified K uses inverse masses plus contributions from both contact arms and the inverse inertia tensors. The source has extra actor-class/compound-body gates in matrix construction, so the function below accepts the resulting matrix directly.

Let w be biased relative velocity, with normal coordinate z and w.z < 0. Let mu, e and b be the combined friction, restitution and tangential blend. The exact closed-form branch of 0x62A428–0x62A63C is:

```
N = (0, 0, -w.z / K.zz)
F = inverse(K) * (-w)
D = F - N
J0 = (1 + e) * N
Jstick = J0 + b * D
if (mu * Jstick.z)^2 > Jstick.x^2 + Jstick.y^2:
    J = Jstick
else:
    denom = length(F.xy) - mu * D.z
    if abs(denom) <= 1e-5:
        J = (0,0,0)
    else:
        J = J0 + (mu * J0.z / denom) * D
```

The first branch checks whether the blended stopping impulse stays inside the friction cone. The second moves along the same impulse-space direction until it meets the friction cone. Unlike the previous pilot, tangential and normal components are interdependent (off-diagonal K), not two independently clamped impulses. The denominator cutoff is literal 1e-5 at 0x62A420. The reciprocal in the original uses an estimate plus one Newton refinement. Floating-point output differs at the last bits from a mathematical implementation.

This formula was independently tested against a restricted interpreter of the source instructions (actual instructions/constant masks loaded from the local ELF, synthetic physically positive-definite 3×3 matrices, no calls to or execution of the retail game). 1,000 seeded randomized cases matched: 395 stick, 605 slide; maximum absolute error 2.632e-6. The published test fixture contains 48 independently evaluated cases (23 stick, 25 slide), all match the JS reference within 1.827e-6. These are per-contact numerical verification, not measured retail collision playback.

## V14 integration and verified behavior

The browser's **Native material pilot** is now selectable and default for DRVSF. V12 impulse pilot and Legacy push remain. Uses the independent reference code above, a contact matrix built from our planar inertial body and lever arms, and recovered Car/Concrete pair coefficients. The unused vertical contact tangent is given inverse combined mass; this is a planar reduction, not a new 3D physics engine. Four sequential overlap iterations and position correction, rectangular collision geometry, and the existing post-impact yaw adaptation remain the independent lab adapter. No changes to non-contact steering, boost, camera or actual km/h. Damage and ram remain separate.

Headless lab: two-car aligned impact produces 4.891 and 6.392 m/s after the first impact; offset impact peak yaw rate 0.410 rad/s; wall impact remains on correct side of barrier. Ordinary momentum check and full low-speed boost parity pass. Browser scenarios observed rear/offset contacts at 41 km/h with 10.6/10.4 kN·s impulses and wall contact 42 km/h with 23.0 kN·s. These are **our pilot** results. No native Godot integration yet.

Remaining: exact retail mesh/part materials, manifold generation/continuous contact times, special actor-class branches and mass handling, repeated contacts and world scheduler iteration timing, and matched original-game telemetry. A single mathematically verified collision solve does not establish numerical parity for a complete car crash.

## Follow-up: retail compound shapes and special responses

The vehicle-archive audit now verifies the ordinary Car material on 4,077 detailed shapes, the runtime Tyre assignment, and the actual Ramp Truck CarRough shapes. See [retail collision geometry](DRVSF-NATIVE-CONTACT-GEOMETRY.md), [material assignments and archive audit](DRVSF-NATIVE-COLLISION-MATERIALS.md), and [special collision branches](DRVSF-NATIVE-SPECIAL-COLLISIONS.md). These supplement, rather than replace, the earlier V14 implementation. The live lab remains unchanged while the complete 3D solver is researched.
