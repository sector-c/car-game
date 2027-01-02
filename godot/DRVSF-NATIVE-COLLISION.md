# PS3 collision response investigation

The current lab's collision code came from the Sega Rally comparison, not Driver SF. Wall handling uses a penetration push, `WallLoss=1.5`, fixed .9 m width/2 m half-length and next-tick speed loss. Car-car handling uses the same fixed boxes and an arbitrary exponentially decaying positional shove, not momentum transfer; the Driver SF candidate ignores the carPush input entirely. The demo's parked car was using the old handling model. These are verified reasons collisions feel unlike DSF, independent of boost.

## Recovered rigid-body primitives

From the authenticated PS3 EBOOT ELF used in the earlier studies:

- Lua `applyImpulseAtPoint` binding table 0xCD8180 → 0x23AA38 converts vehicle-space inputs (both with W=0) through the vehicle matrix and passes impulse and relative point to 0x563A3C → 0x5B3AF4 → 0x6398A0.
- The ordinary rigid-body branch at 0x639AB0–0x639B18 adds impulse times inverse mass to world linear velocity (body record+0x40) and adds the cross product of relative lever arm and impulse to the angular-momentum accumulator (+0x50). The lane-swizzle mask at 0x639850 is the YZX rotation. This directly shows a point impact can change both velocity and rotation.
- At 0x61EBC0–0x61EC6C the point-velocity query converts +0x50 through the inverse-inertia matrix (+0x60 through +0x80), computes angular velocity crossed with relative arm, then adds body linear velocity. Hence contact speed depends on rotational motion too, not merely the car center's velocity.
- These confirm the standard Newton-Euler point impulse primitives: v' = v + J/m; L' = L + r×J; contact velocity = v + ω×r. They do **not** by themselves recover the unpublished ordinary contact constraint solver's impulse magnitude, restitution, friction or material tables.

## Native post-collision stabilization

A distinct native parameter exists for `postCollisionDamperStrength`, default 1.0, with Lua binding 0x23DB70 and getters/setters 0x55CC14/24/34 (game vehicle +0xE8). Source XREF 0x59AE50 reaches it in the post-impact routine 0x59AAD8–0x59AF44.

The qualifying contact paths at 0x5A1D2C and 0x5A1F64 stamp vehicle control+0xAC4 with current physics time (tick counter × literal 1/120 s); the latter is a particular event type 3 whose exact enum label is not independently established. 0x59B6A8 invokes the damper before the vehicle job on the selected physics update. It computes elapsed time since contact and skips after 2 seconds. Several flags and direction/rotation gates restrict when the effect is allowed, so not every touch should automatically trigger it.

Using elapsed time t in seconds and stored ramp s (runtime +0xA4), the eligible scalar branch at 0x59ADC4–0x59AEA8 is:

    s = min(1, s + 0.15)
    w = s * min(1, 2 - t)     // t in [0,2)
    local angular-momentum Y *= 1 - min(1, damperStrength*0.05)*w
    runtime traction-control scalar (+0xA0) = 1 + 0.33*w

When excluded/expired the stored ramp clears and +0xA0 begins with 1. Constants are at 0x59AA90+0x34=.15, +0x38=.5, +0x3C=.05, +0x40=.33; the source calculates 2*(2−t)*.5 and caps at 1. The damped vector is converted to body-local axes, only the local Y angular-momentum component is multiplied, and the updated vector is transformed back and written via 0x6405D0. For a yaw-only comparison this is equivalent to damping yaw velocity with diagonal inertia, but native storage is angular momentum, not arbitrary heading or linear speed loss. The same packet+A0 field multiplies the lateral tire cap recovered in [force consumers](DRVSF-NATIVE-FORCE-CONSUMERS.md), so recent eligible impacts can make the car easier to recover rather than simply robbing linear speed.

Seven eligible updates ramp to full weight; strength 1 then reduces local yaw momentum by 5% per invocation for the first second, tapering over the second. The tire control may reach 1.33. The actual vehicle-job invocation timing and all flag gates still need dynamic confirmation; do not equate this with a per-render-frame damping constant.

## Status

Independent point-impulse and post-impact scalar reference and fixtures: `web/handling-lab/dist/js/native-collision-reference.js`, `node check-native-collision-reference.mjs`. The contact point, impulse and damper equations are derived from the traced instructions; fixture results are mathematical verification, not retail collision parity. The actual native contact solver and surface material restitution/friction remain to be recovered.

## V12 browser comparison

The optional planar contact adapter replaces legacy shove only in DRVSF modes; Sega Rally retains legacy contacts. It uses per-car Carkit body extents, donor mass, yaw inertia and longitudinal center of gravity; rectangle intersection and clipped overlap estimate the contact point. Finite walls use their rendered thickness and previous approach side. At a contact, a normal impulse based on relative point velocity and effective mass is applied in equal and opposite directions to two vehicles; the friction impulse is limited by the normal impulse. The wall is a static body. Angular momentum changes with the lever arm. Penetration correction and four sequential contact iterations are independent prototype choices. There is a vertical-overlap check, but this is not the complete 3D rigid-body manifold solver and does not handle continuous high-speed tunneling in all cases.

The independent pilot uses restitution 0.10 car/0.12 wall and friction 0.32 car/0.28 wall. These are **not** recovered retail material values. The source-backed yaw recovery runs at a provisional 60 Hz recurrence after qualifying pilot impulses; native job cadence and eligibility are not yet fully established. The source's lateral-control multiplier is not applied to the pilot tire cap because they are structurally different. Native gameplay damage/ram is a distinct pathway, documented in [collision damage and ram observations](DRVSF-NATIVE-COLLISION-DAMAGE.md), not included in the pilot.

The lab starts with Impulse pilot in DRVSF and offers Legacy push for comparison. Free drive, Rear impact, Offset impact and Wall impact are selectable. Rear/offset start at 12 m/s on tarmac; wall starts at 12 m/s on the snow boundary. Numerical fixtures pass for momentum conservation, contact geometry, rotation, separating contacts, wall response, and actual preset scenes. In the reference script, rear-impact speeds after contact are 5.069 and 6.220 m/s; offset peak yaw rate is 0.280 rad/s. The no-contact boost comparison matches the pre-existing solver exactly over 60 ticks. The old motion and camera checks also pass. Browser smoke testing observed rear and offset contacts around 41 km/h (10.3 and 10.1 kN·s) and wall contact at 42 km/h (23.3 kN·s); the Legacy toggle resets the same scenario and correctly disables impulse telemetry. These are pilot simulation outputs, not measurements of retail DSF.

Next: recover the native physical manifold/constraint generation and material table, identify its actual integration cadence, and compare a controlled collision in the original game. Damage coefficients must not be reused as physical collision coefficients.
