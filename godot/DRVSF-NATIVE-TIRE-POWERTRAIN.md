# PS3 native tire, steering and coupled-powertrain recovery

## Scope and result

This is the next research milestone after V17. It does **not** change the published handling lab or claim complete native physics. The independently expressed boundary functions are designed to validate the next implementation before replacing the existing comparison. Reference inputs are synthetic, and no executable, archive, vehicle table or original model is included.

Source references use the owner-supplied PS3 executable (SHA-256 `9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050`) and decoded vehicle spool (SHA-256 `e388bbbc22af58c57e522fdd1ced8bd54071f715a54e755fc8f2e51c16c63d43`). The 150 ordinary VO3D handling records were read locally, and parameter IDs were reconciled with the PPU initializer at 0x5809C0. DB addresses below are embedded SPU program offsets in the ELF.

Run the persistent synthetic regression fixtures from the repository root:

```sh
node tools/drvsf/native-driving/check-native-driving-reference.mjs
```

89 retained source-boundary fixtures pass (64 steering, 8 tire, 3 core powertrain, 4 forward entry, 2 wheel target, 8 negative-blend split), plus seven structural mapper assertions. These are **instruction-interpreter** comparisons, not a retail telemetry result or hardware bit-for-bit parity. The source research also evaluated 4,000 randomized steering inputs, 900 ordinary tire cases and 100 coupled RPM cases. The larger research sets and ten-step private donor launch check are distinct from the checked-in synthetic subset.

| Boundary | Python/source-interpreter research | Retained JS max absolute discrepancy |
|---|---|---|
| Steering combine/slew | 4,000 cases; 0.00005074 native angle units maximum | 0.00002935 native angle units |
| Ordinary tire | 900 cases; approximately 0.0000092 side/0.0000059 longitudinal native output-unit maximum; utilization error up to 0.000214 | 0.0000003843 native output units |
| Coupled RPM | 100 cases; engine <=0.000917 RPM, driven <=0.001676 RPM | 0.0004862 RPM |
| Forward entry test subset | source comparisons with gear selection and limiter branches | 0.0005137 RPM |
| Wheel target distribution | two axle-flag cases | 0.00000110 m/s |
| Negative-blend differential weighting | four share and four side-factor cases | 0.000000048 factor |

Small discrepancies are expected because the reference uses JS doubles rather than SPU float lane arithmetic, estimates and intermediate rounding. The source interpreters themselves are not a PS3 hardware conformance suite.

## 1. The drivetrain architecture

The most important discovery is that this is **not four independently integrated wheel angular velocities**. The engine and a driven RPM state are solved together implicitly every 40 ms, producing a physical-looking target speed that is subsequently distributed to the individual wheels. Individual tire forces then respond to their own motion, target speed, contact and material. The browser experiment was using much simpler longitudinal force and slip logic.

### PPU configuration mapper (0x539B90–0x539E58)

The state is constructed from the resolved handling parameter array at config+0x2D50. VO3D records override selected defaults. Use parameter IDs, not guessed real-world gear ratios.

| State offset | Source parameter ID / operation |
|---|---|
| +00 base torque | p18 × dynamic scale |
| +04 idle RPM, +08 max RPM | p40, p42 |
| +0C maximum gear | int(p282) |
| +10..+28 ratio array | p275..281; positive reverse ratio is multiplied by −0.25 |
| +30, +34, +38, +3C | p184, p183, p185, p186 |
| +40 | p518 |
| +44, +48 | p360, p361 × dynamic scale (only +48 is scaled) |
| +4C, +50 | p355, p356; only nonpositive values replaced by 0.001 |
| +54 limiter | p364 |
| +58, +5C, +60 engine loss coefficients | p357, p358, p359 |
| +64 driven loss coefficient | literal 0.002 |
| +68, +6C, +70 | p362, literal 1, literal −0.1 |
| +74 | int(p516 × 25) |
| +78, +7C, +80 torque-curve values | p522, p524, p523 |
| +84 clutch coefficient, +88 clutch cap coefficient | p569, p570 |

Constructor 0x539E68 uses scale=1, sets gear=1, engine=idle, driven RPM=0 and engage=0 for a stopped vehicle. Moving initialization 0x5399F8 selects a gear based on eligible predicted RPM and torque curve divided by ratio. 0x5398A8 sets engine/driven RPM based on the mode byte; it is not the same as the runtime gear transition. Live callers 0x59C5A0 and 0x5B5008 pass vehicle+0x98 as dynamic scale, including scale changes to both base torque and +48.

For a repeatable aggregate audit on the owner's decoded spool, run `python tools/drvsf/native-driving/audit_native_driving.py PATH_TO_DECODED_SPOOL`. This prints aggregate counts and distributions, not individual vehicle records.

Aggregate check over all 150 resolved vehicle records: median p40=650 RPM, p42=6500 RPM, p355=.011 and p356=.01. Median ratio p276=.326904; these are native coefficients, not conventional 3:1 ratios. Inertia constants are likewise native solver values, not kg·m². Do not substitute real-world numbers as if the units were conventional.

### SPU coupled RPM solve (0xDB1DD0–0xDB2160)

State engine RPM e=+94, driven RPM d=+9C, gear g=ratio[+98], clutch engagement +90. Let hE=.04/+4C and hD=.04/+50. Let s=e−d/g, cap=.25×baseTorque×engage×clutchCap. If abs(s)>.1, clutch coupling K=sign(g)×clamp(s×clutchK,−cap,+cap)/s, otherwise zero.

Native 0xDB0030 converts speed to gear-relative RPM:
`rpm=speed/(scale44*radius48*g*.104719743)`.
The target driven RPM is g×rpm. Define w=d−target; T=inputLoad×radius48. When abs(w)>.0001 use L=abs(T/w), Ts=sign(T/w)×T; otherwise L=0 and Ts=T.
Engine losses E=drag0+e×drag1+abs(e)e×drag2; driven losses D=inputScale×d×dragDrive; input I=.25×baseTorque×torqueMultiplier.

```
B = 1 + hD*(L + K/g)
A = 1 + hD*L
R = e + hE*inputScale*(I - E)
Q = d + hD*(-Ts - D + d*L)
eNext = (B*R + hE*K*Q)/(B + hE*K*g*A)
dNext = (d + hD*(eNext*K + d*L - Ts - D))/B
```

Values outside ±20000 RPM reuse the prior state. Flag +C8 bit1 inhibits engine output; acceleration-like state +BC/+C0 expresses change over hE/hD. The unloaded disengaged case can snap driven RPM to the reference target. Exact branches are covered by the boundary code; additional runtime entry modes are not.

The 0xDB18E8 entry evaluates the RPM-dependent throttle limiter and torque curve, engine overspeed countdown, automatic gear-request path and clutch state. The committed `forwardEntrySubset` reproduces the tested forced-disengagement/forward entry path (r7=1). A second separately validated boundary, `ordinaryLaunchStep`, covers low-speed ordinary launch (r7=0), switching mode8D to 0 and using engage=clamp(engage−ramp70,0,1); the mapped ramp70 is −.1 per 40 ms. Guard: gear 1, positive throttle ≥.1, idle ≤ engine ≤ .9×max, abs(speed) < 2.5×abs(idle×ratio1×scale44×radius48×π/30), no forced/reversal/shift in progress, and no DB0AE0 gear change. We tested ten prescribed speed inputs (0, .3, … 2.7 m/s) on the private, resolved Pacer profile with no input load, and compared sampled endpoints to native source execution: max RPM difference 0.000102, engagement from 0 to 1 in ten steps. This is a boundary check on controlled speed, not a measured retail launch.

Runtime shift routine DB0AE0 is source-traced: control and speed change interpolate p184/p185 and p183/p186 down/up thresholds; adjacent ratios are evaluated against predicted RPM and torque-curve score, with a 5% preference threshold. The source also uses the current engine-versus-coupled-RPM comparator, shift delay +B4 from +74, and clutch mode bytes. The complete higher-speed and reverse state machine has **not** been independently ported. These narrow entry helpers are deliberately not offered as a full automatic transmission.

### Individual wheel target distribution and downstream coupling

0xDB39C8 averages qualifying driven-wheel motion; 0xDB3B18 runs the coupled powertrain, 0xDB0148 returns post-solve linear speed d×scale44×radius48×π/30. Difference Δv is assigned via 0xDB9CA0–0xDB9D88. Source resets the target for grounded eligible wheels to current wheel+140 speed (otherwise .99×prior target), then adds:

```
wheelTarget += deltaSpeed * (wheelByte174 ? axleBias : 1-axleBias)
               * (1 + (perWheelFactor-1)*blend)
```

Bias is p371 (+331C), blend is normally 1−p497 (+3514); the negative-blend branch uses its magnitude and additional grounding/paired-wheel rules. Common correction at DBA138–17C uses (E20+pairedWheelScalar−wheelScalar)/E20. If minimum factor is negative and abs((maximum−minimum)/eligibleCount)>1e-5, shift and normalize the factors. The negative-blend branch is particularly important for ordinary vehicles. At DBA2A8–DBA364, with L=vehicle+C8 and R=vehicle+CC, pre=pre-solve driven speed and Δ=post−pre:

```
share = min(L,R)/(L+R)
x = abs(pre/Δ)*p368/(2*p369)
w = x < 1-share ? share*x/(1-share) : share
factor = ((wheelX>0)==(R>L)) ? 2*(1-w) : 2*w
```

The weighted share and side factor boundaries were instruction-tested independently. The final blend magnitude uses abs(1−p497). The paired-wheel index helper maps i<4 to i^2 and otherwise i^1. The surrounding contact-state selection may replace the factor by 0, 1 or 2 depending on the two raw compression-threshold checks and material flags. Those decisions are source-traced, but the full differential loop and provenance of the L/R runtime inputs are not independently verified. No assumptions about actual axle layouts should be made from these formulas alone.

Crucially wheel+14C is **linear speed in m/s**, not torque. 0xDB5950–0xDB599C subtracts wheel-forward × target speed from point velocity. 0xDB6ED4–0xDB6F2C also subtracts forward×target×.04 from the stored contact displacement. This closes the connection between the RPM solve and the tire response.

p497 resolves to >1 in 120 of the 150 records (median 1.4), so recovering the surrounding contact-state selection and input provenance is important rather than optional. Treat the simple distribution function as a verified boundary, not a complete differential.

## 2. Tire response (0xDB5560)

The ordinary branch tracks lateral angle and longitudinal slip separately. Raw angle uses a rational arctangent approximation with a speed floor of 5 m/s. Longitudinal slip is (targetSpeed−actualSpeed)/max(1.5,abs(actualSpeed)). Both have memory, speed-dependent filtering, capped state and cross-axis suppression. The low-speed branch uses a contact-displacement history rather than a pure instantaneous velocity approximation.

The tire model blends continuously from elastic grip to dissipative sliding based on a joint utilization value U; it is **not** merely a static friction circle. Tire parameters include p367 lateral coefficient, p368 force-scale input coefficient, p369 longitudinal coefficient, p517 alternate axle multiplier (byte174 zero), p514/p515 cross-axis coupling, p376–378 slip-speed gain and p525 surface-response scaling. Pressure at the tire boundary is vehicle+A0 × vehicle+94 × vehicle+98 × runtime+D4, not automatically a normalized physical load. Tire input multipliers combine runtime+C0 axle/sign-selected lanes. Contact attenuation is 1−max(0,p4−compression)/contactDenominator. Terrain alignment, material extra response, low-speed augmentation and combined-utilization adjustment can change the tire force output.

Exact scalar formulas are in `native-tire-reference.mjs`. It consumes native-coordinate velocity, orthogonal wheel axes, surface normal, native pressure, prior filters and contact history. The per-job outputs are native force-output vectors and scalar; their final conversion into chassis impulses needs the downstream job integration. They are **not calibrated newtons**. Both ordinary longitudinal and lateral outputs were verified on synthetic cases. Nonordinary wheel byte177, disabled forward output, and contact rejection paths are source-inspected; the broader numeric suite covers ordinary enabled-forward contacts, including rejected attenuation, reverse, high/low speed, material-extra and arbitrary normals.

SPU 0xDB9350 adds a separate rolling-resistance vector, proportional to wheel longitudinal speed × min(1,abs(speed)) × (−.25×p13/wheelCount) × surface lookup × max(0,runtime+0). This is outside the combined-slip boundary.

## 3. Steering and drift recovery (PPU 0x599D78 onward)

The source computes front-wheel and body slip angles from different velocities, along with a speed-dependent steering blend and a grip-based high-speed steering target. At very low speed it favors input×steering lock. At speed, tire-grip-derived control plus front-slip countersteer and a yaw correction shape the target. Source combines that target with the input angle using body sideslip. It then moves through three different angular slew rates: returning toward front-slip angle, steering within the near band, and steering outside it. It also includes an optional direct-input proportional path. This is much richer than an arbitrary speed-dependent maximum steering angle.

Confirmed defaults from the PPU initializer: p379=1, p380=1, p381=2, p382=.05, p383=10, p384=30, p385=1.5, p386=3, p387=2.5, p388=1, p389=7, p390=3, p391=1, p470=15, p494=p495=0. All 150 vehicle records resolve those IDs; many override the slew parameters. None override p494 or p495 in these base records, so the optional direct-input path is disabled there by default. The final steering block is independently verified against the native instructions. Upstream target formula at 0x59A258–29C and velocity handling were traced separately but are not yet part of the same numerical parity claim. Native sign conventions must be translated explicitly into our game axes; reverse currently needs more integrated checks.

## 4. Next gate before V18 (historical; see the completed V18 ordinary coupling report)

Keep V17 as the stable playable baseline. Do not substitute these independently tested components into the planar lab with guessed pressure, output scaling, differential correction or scheduling. Next work:

1. Finish the negative-blend differential packet inputs and contact-state branches, all runtime clutch/gear branches, and load inputs from the SPU pre-solve; verify actual vehicle parameter mapping and state packets.
2. Recover full wheel-displacement update and tire contact/pressure generation, particularly at low speed, during suspension motion and airborne.
3. Reconstruct native order of wheel velocity/contact update, powertrain step, tire forces, spring forces, angular effects and output impulse consumers. The previous suspension study verified 25 Hz vehicle jobs and the separate 120 Hz world tick plus linear-output conversion. Reuse those, not arbitrary force multipliers.
4. Validate coupled stepping with representative direct-donor profiles and independent synthetic traces, including brake/launch, reverse, steady speed, drift recovery, bump/curb, and split traction. Then add selectable V18 and compare against V17. Retail trace measurements remain the final external validation; static source recovery is not proof of identical driving feel.

The current work establishes the actual architecture and key numerical boundaries, significantly reducing uncertainty around why Driver feels different. It does not yet establish the complete original 3D runtime.


**V18 follow-up:** [ordinary native coupled vehicle pipeline](DRVSF-NATIVE-COUPLED-VEHICLE.md). The complete runtime gearbox and differential, corrected non-driven tire output, rolling resistance, adaptive load and steering preparation are now independently tested and integrated in the browser comparison. The rolling-resistance minimum above supersedes the earlier mistaken maximum.

