# Native curved collision pair completion (V16)

Source: owner-supplied PS3 EBOOT, reconstructed ELF SHA256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050. This independent reimplementation follows the prior [primitive tests](DRVSF-NATIVE-CYLINDER-CONTACTS.md). Source data/code not distributed. Restricted PPC/VMX instruction interpreter approximates the reciprocal/rsqrt estimate with a float32 reciprocal followed by the original refinement; not cycle-accurate PS3 execution.

## Numerical recovery results

| Pair | Arbitrary 3D cases | Targeted degeneracy cases | Maximum error |
|---|---:|---:|---:|
| Box-box | 500 | — | 1.573e-6 |
| Box-sphere | 600 | — | 7.89e-6 |
| Sphere-sphere | 600 | — | 9.98e-7 |
| Cylinder-sphere | 600 | — | 2.16e-6 |
| Cylinder-cylinder | 600 | 600 | 5.812e-7 |
| Box-cylinder | 600 | 600 | 9.537e-7 |

4,700 source cases, zero mismatches against the independent formulations. Cylinder-cylinder targeted case count 391 valid, remaining rejected; box-cylinder 443 valid. General curved-pair cases include arbitrary 3D rotations, positions and dimensions. Near-parallel alignment and strict candidate ties require float32 sequencing. The JS port includes synthetic exact source fixtures for all five curved pair types plus four adversarial inputs; max absolute fixture error 1.1921e-7. These are source-instruction and mathematical comparisons, not retail gameplay telemetry.

### Cylinder-cylinder algorithm, 0x61BA90 → 0x61B7B4

Orient cross axis with opposing center displacement; if cross squared length below 1e-6, reject when transverse distance >= rA+rB; otherwise test radial gap and construct the two opposing axis-edge segments. Test both cap directions (0x61B168), then both side directions (0x61ADD8), strict smaller candidate depth. Cap projection = hA − abs(center projection) + abs(dot(n,hB*b)) + abs(dot(n,radial)); witness is opposing cylinder cap/radial support. In nearly parallel case radial fallback projects center displacement perpendicular to B axis; radial norm² <1e-6 yields zero. Side stage skips if squared center axial projection <1e-6, tests radial overlap but uses **distance from chosen witness to axis** as candidate depth (not overlap). This is a genuine retail quirk. If cross candidate ≤ noncross candidate, 0x61AAC8 solves unbounded closest lines, accepts only segment parameters [0,1] and determinant absolute ≥1e-5; valid cross depth is witness distance, otherwise noncross result.

A near-coincident axial case emits positive tiny depth but zero normal; V16 explicitly rejects invalid normals rather than feed a degenerate basis to the impulse core. Native outer dispatcher filters depth <=1e-5. The raw helper retains source numerical behavior separately from this safety guard.

### Box-cylinder algorithm, 0x61CEF0

1. Three box face axes via 0x61CC40. For u oriented toward cylinder, T=min(1,abs(dot(u,b))), overlap=e_i+h*T+R*sqrt(1−T²)−abs(dot(d,u)). Facing support on cylinder cap and radial rim; pA=pB+u*overlap. Update on <=.
2. Cap axis from 0x61C9C8: h+sum(abs(dot(u,A_i))*e_i)−abs(dot(d,u)); support corner on box, witness on cylinder pB=pA−u*depth.
3. 0x61C468: coordinate descent for nearest point in box to infinite cylinder axis. Clamp each local coordinate, cycle three axes, skip axis with |dot|>.999; stop after two consecutive enabled movements <.001. Reject if squared axis distance exceeds radius²; for distance²≥.001 candidate depth R-distance and true separate box/axis witnesses. Source special zero-depth fallback can return nonpositive depth; wrapper rejects. Our adapter caps iterations at 192 as a pathological-input safety guard.
4. 0x61BCD0: per-box edge, project endpoints onto nearest cylinder cap plane; project center to rim line, solve circle intersection, construct rim tangent and separating axis. Reject negative depth; update on <=.

Float32 rounding: vector adds/subtracts/multiply per component; dot sequential rounded x product then fused y/z accumulation; cross per component first product rounded then fused subtract. Face depth uses nested fused h and radial projection; coordinate descent uses rounded scalar division for threshold, three reciprocal refinements and fused target for accepted step. Rim projection also uses three reciprocal refinements, fused radius²-minus-distance; tangent formed from rim minus cylinder center (not cap center, which changes rounding), final projection two fused additions. The code uses Math.fround and approximate fused operations via JS number before rounding (as in the instruction comparison). See native-curved-contact.js and fixture tests.

### V16 integration

V16 native curved is default, V15 faceted cylinders selectable, V14/V12/legacy unchanged. The complete set of six ordinary primitive pair equations is available; fleet shapes use box/cylinder. All 33 wall impacts at 8/20/40 m/s, rear and offset tests, no-contact boost parity and previous checks pass. Browser rear collision observed 41 km/h and 8.8 kN·s. This retains independent model-fitted colliders and 120 Hz collision sampling in 60 Hz driver; world scene meshes/materials, source actor category overrides, exact original pressure/solver scheduling and retail telemetry still incomplete. Do not confuse primitive-level verification with total game replication.
