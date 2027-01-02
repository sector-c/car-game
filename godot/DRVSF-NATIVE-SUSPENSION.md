# PS3 native suspension and wheel-contact reference (V17)

Scope: independently reconstructed behavior from the owner-supplied authenticated PS3 ELF (SHA-256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050) and the decoded 150-car spool. No game executable, raw archive, model, or full proprietary parameter dataset is published. Mapped DB addresses are embedded SPU code in the ELF, not PPU PC addresses.

## 1. Scheduling and gravity

The PPU dispatcher at 0x59B5A0 accumulates float32 vehicle phase (+0x1510) by 0.008333333767950535 each world tick. When the updated phase is **strictly greater** than 0.03999999910593033, it writes the previous phase plus -0.03166666626930237 and enqueues via 0x59A86C. The ordinary eligible car therefore receives 250 vehicle jobs per 1,200 world ticks (25 Hz average, gaps of four or five 120 Hz ticks). Disabled vehicle conditions bypass the dispatch. The 40 ms constants inside the SPU job corroborate the rate; this is distinct from the world collision solve.

0xDB4DC8 counts qualifying wheel states: wheel +0xF4 compression, +0x164 threshold, material != -2 and +0xF4 greater than p4 feed packet +0xEB4. The gravity path 0xDB4298 reads that count. If zero, it assigns p141 to workspace+0x30.y for continuous body gravity. If nonzero, gravity vector is zeroed and p140 × p0 × 0.04 is added to the linear impulse accumulator's y lane. The initializer at 0x580BA4–0x580BC4 sets both p140 and p141 to -17. This is stronger evidence than the previous PC-only gravity interpretation.

The body output consumer 0x593CA8–0x593DA0 multiplies **linear** output (+0x1340) by float32 1.732925534248352 (approximately 17/9.81) and supplies it alongside **unscaled angular** output (+0x1350) to 0x640D50. For ordinary rigid bodies, 0x640F4C–0x640FE0 multiplies the linear impulse by inverse mass and adds it to body velocity, while adding the angular vector separately. This scale applies to the entire native linear impulse output, not only the springs. V16 did not represent it. It is not a license to scale all of our provisional engine/tire/boost forces by the same amount: those are not yet full native equivalents.

## 2. Spring and damping law

SPU 0xDB8DF0, called at 0xDB98E8. Compression is wheel+0xF4 plus a caller-supplied paired-wheel adjustment. Normal, point velocity, body-up and contact flags come from the packet. An alternate signed-force flag bypasses the ordinary eligibility clamps. The named parameters are corroborated by both the PS3 field reads and the PC 1.04 independent study.

Let x = effective compression, L=p4 (minimum), H=p3 (travel),
k=p1 × (scaled axle ? p505 : 1) × (1+p507 × clamp(x/H,0,1)),
c=p2 × (scaled axle ? p506 : 1).
The scaled-axle gate is zero at wheel byte +0x174 (PPU initializer 0x5AF78C).
For a valid ordinary contact:

* x > H: S=k × [H+5(x-H)].
* L+0.1 < x ≤ H: S=k×x.
* L < x ≤ L+0.1: S=k×(x-L)×10×(L+0.1).
* x ≤ L: S=0; the alternate bilateral flag instead permits k×(x-L).
* d=-dot(wheel point velocity, surface normal)×0.04; if d≤0 multiply c by p508.
* J=max(0,S+c×d), or signed J=S+c×d under the alternate flag.

Note the spring term is in per-job impulse units, so the previous 25× spring conversion and unscaled damping are consistent with an average 40 ms impulse rate. V16 omitted p4's lower transition and the later linear output scale.

Ordinary path rejects nonpositive compression, nonpositive contact input, or surface normal opposing body up. The initial impulse vector F is bodyUp×J. 0xDB90C8–0xDB9344 removes projected residuals along the surface normal, wheel-side vector, and body-forward vector; if dot(residual,bodyUp)>1e-5, it corrects direction while preserving impulse magnitude. Specifically R=projectOut(projectOut(projectOut(F,n),side),forward), t=dot(R,up), Q=up×t-R. If |projectOut(Q,n)|>1e-5, adjust F by Q×|R|/|projectOut(Q,n)| and renormalize to the original length. The alternate flag skips that correction. The wheel velocity state is updated by subtracting the normal velocity component along body up at 0xDB9180–0xDB91B8. Do not confuse that wheel-state update with a separate chassis velocity impulse.

## 3. Geometric and visual travel information

PPU 0x598C50–0x598DB0 saves old compression, then in the ordinary unlinked case computes dot(wheel+0x20 minus wheel+0x10,body-up) and stores it at +0xF4. The linked-body branch has a different position correction using a linked body's location, wheel offset and 0.577×a shape-related scalar. Exact geometry and special pair handling remain to integrate.

The PPU wheel presentation helper 0x59159C–0x59165C (caller 0x591EF4; value written separately to a visual output) computes clamp(x×(1-p1/p469),p4,p3) - modelSetupY - p25, then if its alternate flag is zero constrains it between p292 and p188. Confirmed PS3 defaults: p1=1000,p2=770,p3=.3,p4=0,p25=0,p188=.2,p292=-1,p469=100000; p505=1,p506=1.25,p507=0,p508=2. Read-only audit of the owner-provided decoded VO3D records: 150 unique cars, p188 present on 149 (median .08m), p292 on 114 (median -.10m), and p4 on 28 (median .05m). Presentation clamp is not a hard clamp on physical spring travel.

The Carkit comparison applies source-informed donor travel bounds to our own resting datum, preserving all approved model stances; generated profiles inherit their selected donor's bounds, not a claim to an absent retail vehicle. The source's exact modelSetupY and subsequent wheel kinematics must still be recovered for a strict geometric solver. Script property names antirollTorqueFactor and antirollTimeFactor are registered with defaults 5000 and 1 (0x288CAC–0x288CD0). No consumer was confirmed in this pass; these are not proven mechanical anti-roll bars.

## 4. Verification and browser adaptation

- 2,000 seeded scalar SPU instruction comparisons (both axle flags, ordinary/alternate, positive and negative compression, damping, bump stops and slopes): maximum absolute error .00594 impulse units and normalized error 4.11e-5.
- Another 2,000 seeded vector-path trials, including direction correction and wheel-state projection: maximum absolute impulse-vector difference .00543 and normalized difference 1.22e-4; all tested velocity outputs within 1e-4. Estimates use ideal reciprocal/square roots in the local instruction evaluator before native refinement; these tests are not hardware-bit-exact or retail driving recordings. 32 scalar and 48 vector synthetic fixtures are committed for independent JS regression.
- The V17 ride comparison applies the verified scalar and average linear impulse scaling to the existing heave/pitch/roll adapter, with unscaled angular moments and source-informed wheel visual limits. The drive, camera, steering, speed, boost and collision equations are unchanged. Existing suspension selectable as V16.
- A literal 25 Hz kick experiment was tried; it made the simplified Latudis ride oscillate indefinitely after a .7m drop. The live option instead distributes the 40 ms impulse over 240 Hz ride substeps, preserving mean source force while avoiding this provisional integrator instability. The exact scheduler has independent tests (250 calls over 10 seconds). Native full contact vector, paired-wheel correction, exact ray geometry, 25 Hz job/full 120 Hz body coupling, unsprung mass, and steering/tyre/load interaction remain research, not claimed solved.
- All 11 fleet profiles settle following a .7m drop, an asymmetric bump, braking pitch and cornering roll tests. On flat-ground drops, Coyote reaches -.170m versus -.224m V16 maximum compression displacement and .010m versus .055m upward rebound; settling .75s vs 1.13s. Bullit rebound .007m versus .045m, settling .62s vs 1.15s. These are our numerical test results, not measured DSF behavior. 33 fleet wall impacts pass using V17, as do rear/offset impact and boost parity checks. Browser-tested ride toggle, actual Coyote model, rear impact, and boost.

Run from web/handling-lab:
`node check-native-suspension.mjs`, `node check-native-ride-pilot.mjs`, `node check-compound-contact.mjs --curved --ride`.


**V18 follow-up:** [ordinary coupled vehicle pipeline](DRVSF-NATIVE-COUPLED-VEHICLE.md). PPU 0x5BB05C–0x5BB06C constructs the rigid body with mass p0 × 1.732925534, cancelling the matching linear impulse gain. The V17 comparison's unscaled mass caused extra rebound; V18 preserves the exact 25 Hz impulse schedule (no smoothing) and uses the recovered mass and inertia. All 14 lab profiles settle after the .7m drop.

