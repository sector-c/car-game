# Native boost consumers and high-speed governor

This is the next pass after [SPU pressure recovery](DRVSF-NATIVE-PRESSURE.md). It follows the three intermediate pressure factors into the PS3's ordinary vehicle job, rather than substituting them directly into our independent handling solver. All addresses beginning DB refer to mapped raw-SPU code in the same authenticated, user-supplied PS3 ELF (not SPU local-store addresses). No executable bytes or vehicles are committed.

## Parameter layout confirmation

The SPU config base for the 4-byte parameter slots is +0x2d50. Thus p160 is +0x2fd0, p367 is +0x330c, p368 +0x3310, and p517 +0x3564. PPU layout is different: the separate p160 getter 0x55B988 uses descriptor+0x3060+0x280. Both read the same p160 and convert mph to m/s with approximately 0.4470193, independently corroborating the native top-speed identification. PC reverse-engineering documents naming and units for [p160/p367/p368/p517](https://github.com/xob0t/driversf-forza/blob/master/research/handling.md); the addresses and equations here were obtained from the supplied PS3 executable, not PC offsets.

## 1. Actual high-speed governor

Job caller 0xDB9BC4 invokes 0xDB49D0, after the pressure update. This is where workspace +0x00 is set. The numerator is **absolute signed forward velocity**, the dot product of packet+0x40 (linear velocity) with packet+0x20 (body-forward vector), calculated by 0xDB4370. It is not HUD speed, and not the velocity magnitude when sliding sideways.

Let x = |dot(V,forward)| / (p160_mph × 0.4470193386), t = the filtered throttle/control at workspace+0xe4. The source uses:
- Below the float32 0.9 threshold: G=1.
- 0.9 <= x <= 1: G=1−t×((x−0.9)×9.99999714)^4. Power routine 0xDB2AE0 is called with exponent four at 0xDB4B84.
- x > 1: G=1−t, plus a distinct overspeed impulse into workspace+0x10, with scale −0.02×mass×clamp(x−1,0,1) times the **full linear velocity vector**, when moving (0xDB4A80–0xDB4B24). Rigid-body mass at packet+0x80 is confirmed by PPU 0x5997F0 calling inverse-mass getter 0x639C20. The input V is copied from body velocity via 0x624C80 at 0x599780. This is a per-update impulse accumulator, not a hard teleport or speed clamp. At the already-established 40 ms SPU interval the corresponding velocity change from the correction alone is approximately `-0.02 * V * clamp(x-1,0,1)` per update, before other forces.

| Normalized forward speed | Full-throttle governor G |
|---:|---:|
| 0.89 | 1 |
| 0.90 | 1 |
| 0.95 | 0.9375 |
| 0.98 | 0.5904 |
| 1.00 | near 0 (float rounding) |
| 1.10 | 0 plus decelerating impulse |

Critically, **the ordinary governor does not read boost pressure or any of its gains**. It reads the stock p160 parameter and throttle/control. The previous lab's guessed +2.5 m/s speed-cap increase, linear fade and squared governor are not this routine.

## 2. Pressure thrust in the powertrain

The normal drivetrain call 0xDB9F9C → 0xDB3B18 constructs the powertrain control vector. At 0xDB3CE8–0xDB3F84, workspace+0x00 (governor) and workspace+0xd0 (thrust factor) are multiplied together, then with the vehicle-packet+0x90 scalar and the helper 0xDAFEA0. That helper supplies .8 if packet+0xe80 exceeds .9, else 1. The resulting preferred scalar is passed as argument r9 to 0xDB18E8 and used in its coupled calculations (0xDB1940, 0xDB1FA8, 0xDB1FB0, 0xDB2010):

    k = G * thrustGain * engineTweak * (driveControl > .9 ? .8 : 1)

The +0x90 engine-tweak interpretation has independent PC corroboration; the SPU offsets and scalar multiplication are confirmed. This control scales terms before solving coupled dynamics. It is not a direct multiplication of the final on-road force. At sustain, thrustGain=2.5 from the pressure solver, and if G=.9375, engineTweak=1 and the secondary condition is absent, k=2.34375. The whole clutch/engine/driveline and tire-load solve is broader than this recovery.

## 3. Pressure traction in a lateral cap

At 0xDB9520–0xDB9548 the preferred lane of the workspace+0xd0 gain vector is shifted **four bytes**, reading the tractionGain at +0xd4. It is multiplied by the preferred scalar of vehicle packet+a0 and the +94/+98 scalar fields, then passed as argument r5 into the per-wheel calculation 0xDB5560 via 0xDB9634.

The receiving function preserves r5 as r94 at 0xDB5598. At 0xDB5CC8–0xDB5D6C it uses that product to multiply config p368, then .1, and divides by p367, with a conditional p517 scale when the wheel/axle flag selects the rear stiffness. A scalar filtered slip-related state at wheel+0x148 is clamped in magnitude to that result when exceeding it.

    C = packet.a0 * packet.94 * packet.98 * tractionGain
    effectiveLateralStiffness = p367 * (rear ? p517 : 1)
    absSlipCap = .1 * p368 * C / effectiveLateralStiffness

The code preserves the sign while reducing the state magnitude. This demonstrates why a boost-related increase in traction belongs at a lateral force-limit/input stage, not an arbitrary all-wheel grip multiplier. The three packet control fields are left explicit in the independent reference because their complete dynamic semantics have not yet been verified. Later force multipliers and wheel load also matter. The PC research independently identifies p367 as lateral stiffness, p368 as grip/force limit and p517 as rear stiffness scale.

## 4. What happened to topSpeedIncrement?

It produces the third factor, workspace+0xd8, in the SPU pressure update. The ordinary governor at 0xDB49D0 does not consume it. In the traced ordinary SPURS job, the explicit workspace gain loads at 0xDB3CEC (preferred thrust word) and 0xDB9520 (second traction word) feed their respective scalar operations; no separate top-speed-lane consumer was established. Several other apparent +0xd0 effects turn out to be reads/writes within wheel or vehicle state, or the fourth workspace lane +0xdc, not the third gain. The vector load at 0xDB3CEC is not proof all four words reach material scalar outputs. The PPU parameter field only had the initialization and simulation-packet-copy references in the inspected region.

Do not treat that third factor as a literal 3.5× top speed, or +2.5 m/s, without a verified consumer. It may be a legacy/unused control for this normal solver path; another mode or untraced alias could still use it. The verified normal governor remains tied to p160.

## Verification and scope

- A private instruction-semantic evaluator ran the SPU governor's control flow for 10,001 seeded inputs (positive and negative world velocity, transverse velocity, different p160/accelerator/mass). The independent JS formulation matched within 1.63e−6 absolute governor gain, 0.00154 absolute impulse units and 1e−4 relative impulse error (denominator floor 1). Dot product, magnitude and power helpers use ideal reference math/float32 rounding in the evaluator; hardware reciprocal estimates and actual retail scheduling are not claimed bit-exact.
- `web/handling-lab/dist/js/native-force-reference.js` implements the governor and overspeed impulse, the verified scalar powertrain-control composition, and the lateral cap. `node check-native-force-reference.mjs` covers hard cases, lateral projection, partial throttle, traction and alternate axle stiffness. The latter two sub-equations have algebraic fixture tests, not full downstream native drivetrain parity.
- [Native pivot follow-up](DRVSF-NATIVE-PIVOT.md) corrects the camera's ordinary speed distance sign, recovers the speed pivot, local mount and orbit-return formulas, and corrects the prior contact yaw coefficient to 0.5. The independent orientation and pivot tests cover these changes.

The control equations are now sufficient for building a native-informed comparison of the existing lab; they are not a full port of the implicit drivetrain or 3D tire/contact solver. Keep previous handling modes available. Runtime telemetry is still necessary to calibrate the original car speeds and force evolution and the camera's special noise/terrain/obstruction callbacks. The live lab's handling and camera are unchanged in this research commit; its independently requested texture filtering improvement is live.
