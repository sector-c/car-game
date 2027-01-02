# Native nitro pressure and physical gains (PS3)

This is the follow-up to V10's camera-only pressure adapter. It describes the recovered pressure state machine and the three gains supplied to the physical vehicle solver. The exact downstream tire/engine/speed-limiter usage is not fully mapped. The independent lab's physical boost force and deployed V10 camera are unchanged; the new standalone reference makes those later changes testable.

## Provenance

The owner's PS3 EBOOT.BIN (SHA256 8f327eaa82ab5e943cbc6d2d122cbe19d1195dfd3ee6230abb973931fdf44578) was decoded locally. The reconstructed ELF hash 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050 matches the V10 study; both nonempty PT_LOAD segments authenticated. Script tuning was independently re-read from the owner's SDAT archive, specifically the nitroability.lua chunk at 0x3559b. No game bytes, extracted scripts, keys, or disassembly are included in the repository.

## Finding the solver

The PPU functions at 0x569128 → 0x5B9A28 initialize the vehicle configuration and reset fields at runtime offsets +0xa8, +0xac and +0xb0. Parameter names were reconciled with the native setter table at 0xD2A524 and their handler stores, the ability setup call at 0x3E7BA0–0x3E7BC8 and the simulation packet copies at 0x5998E4–0x599948 / 0x5BB834–0x5BB8A0.

The remaining physical integration is in the embedded SPURS vehicle job. The trace addresses below are **mapped locations in the PPU ELF containing the raw SPU job**, not PPU instruction addresses or SPU local-store runtime PCs. At 0xDB9B88–0xDB9B94 the job calls the pressure integrator at 0xDB1128; the branch paths through 0xDB1568 manage the envelope. The state accessed there matches the PPU input and output offsets. The arithmetic uses a literal float32 0x3D23D70A = approximately 0.04 seconds per call; this proves the integrator's fixed 40 ms step, not that every game system runs at 25 Hz.

| Lua name | Ability object | Vehicle config | SPU packet |
|---|---:|---:|---:|
| nitroThrust | +08 | +c68 | +ea0 |
| topSpeedIncrement | +0c | +c70 | +ea4 |
| heatUpTime | +10 | +c74 | +e88 |
| attackTime | +14 | +c78 | +e90 |
| decayTime | +18 | +c7c | +e98 |
| releaseTime | +1c | +c80 | +e94 |
| coolDownTime | +20 | +c84 | +e8c |
| pressureMax | +28 | +c88 | +e9c |
| tractionTweak | +40 | +c6c | +ea8 |

Runtime phase +a8, pressure +ac, timer +b0, heat +b4. The accessor at 0x5B9A68 returns these state items to the PPU camera/ability logic. Phase 0 is released, 1 held, 2 overheated/cooling. Input handlers at 0x5A6AA4–0x5A6B00 and 0x5A7B34–0x5A7BA8 set the timer to attack + decay + release on entering held phase and clear held phase on button release. Meter/eligibility are separate.

## Reconstructed equations

For normal story mode use heatUp=-1 (disables heat buildup), attack=decay=release=coolDown=.05, maximum pressure 1.5, thrust 1.5, topSpeed 2.5, traction .2. These are confirmed original script values, not estimates.

At positive timer, the stage boundaries are evaluated before subtracting .04:

- **Attack:** timer >= release + decay; increase pressure by maximum × dt / attack and clamp to maximum.
- **Decay:** release < timer < release + decay; add (1 − maximum) × dt / decay and clamp from below to 1.
- **Sustain:** timer <= release, phase held and heat < 1; keep timer at release, pressure at 1.
- **Release:** otherwise subtract dt from timer and dt / decay from pressure (yes, the native decrement divisor here is the field named decayTime). Clamp pressure to zero.
- Heating rises by dt / heatUp only when the parameter is positive; cooling decreases heat by dt / coolDown only when positive. If heat >= 1, phase becomes 2 and timer is replaced with coolDown × pressure. In phase 2, the output gains remain unity while heat and pressure decline; phase resets when heat runs out. A nonpositive timer clears the normal active state.
- The early pulse may continue its attack/decay for a few steps after releasing the control; the held state only governs the sustain branch. It is not a per-frame interpolation based solely on the button.

At 0xDB1368–0xDB13A8 the three physical gains are:

    thrustGain     = 1 + pressure × nitroThrust
    tractionGain   = 1 + pressure × tractionTweak
    topSpeedGain   = 1 + pressure × topSpeedIncrement

The resulting workspace fields are +d0 (thrust), +d4 (traction), +d8 (top-speed-related). They revert to unity when inactive/cooling. These are **intermediate factors**, not a claim that the car's literal top speed becomes 3.5× or engine torque independently becomes 2.5×. The code at 0xDB3CEC→0xDB3F70–0xDB3F84 multiplies the gain vector with other vehicle-dependent factors before passing it into 0xDB18E8; the traction lane is separately multiplied into a factor at 0xDB9520–0xDB9548. Later branches also scale whole groups of gains (0xDB6180 and 0xDB64E0). Correct physical use requires continuing those consumers rather than replacing the existing lab's governor with 3.5×.

## Captured scalar trace

Input press just before first solver step; release after 6th step. Reflects the reconstructed native instructions using normal tuning, not an emulated retail playthrough.

| Elapsed (s) | Phase | Pressure | Thrust factor | Traction factor | Top-speed-related factor |
|---:|---|---:|---:|---:|---:|
| 0.00 | inactive | 0 | 1 | 1 | 1 |
| 0.04 | attack | 1.20 | 2.80 | 1.24 | 4.00 |
| 0.08 | attack | 1.50 | 3.25 | 1.30 | 4.75 |
| 0.12 | decay | 1.10 | 2.65 | 1.22 | 3.75 |
| 0.16 | sustain | 1.00 | 2.50 | 1.20 | 3.50 |
| 0.20–0.24 | sustain | 1.00 | 2.50 | 1.20 | 3.50 |
| 0.28 | release | 0.20 | 1.30 | 1.04 | 1.50 |
| 0.32 | released | 0 | 1 | 1 | 1 |

The camera's native live-pressure input should ultimately be supplied by this state, not by V10's smooth visual approximation.

## Independent reference and tests

- `web/handling-lab/dist/js/native-pressure.js`: scalar state machine and a 40 ms input adapter.
- `web/handling-lab/check-native-pressure.mjs`: story pulse, early release, positive heat/cooling, output factors and render-rate independence tests.
- Two seeded sets of 10,000 randomized steps of the privately interpreted SPU instruction sequence (including varied heat and timing tunings and all phases) were compared against the independently expressed scalar equations. The first floating-point formulation was within 3.83e-7 absolute error; the float32 JS reference matched the second fixture set exactly under the local interpreter's arithmetic. Reciprocal estimate instructions use ideal reciprocals before the native refinement sequence in that interpreter; this is not a claim of bit-exact PS3 hardware timing or reciprocal estimates.
- Next: identify the final torque/tire/limiting equation consumers and synchronise native physics and camera scheduler against measured reference behavior. Do not turn intermediate gains into unverified vehicle speed caps.

See also [native chase orientation](DRVSF-NATIVE-ORIENTATION.md).

See [native pressure downstream consumers](DRVSF-NATIVE-FORCE-CONSUMERS.md). The traced ordinary speed governor does not use the top-speed boost factor.
