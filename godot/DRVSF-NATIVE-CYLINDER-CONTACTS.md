# Further native 3D primitive contact verification

Source: owner-supplied PS3 EBOOT, reconstructed ELF SHA256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050. The exact ELF was restored and its digest reverified. This is independent mathematical/algorithmic research; original game code and binaries are not distributed.

## Instruction-level numerical verification

A restricted in-memory PPC/VMX interpreter executed the actual primitive routines with synthetic rotated shapes, compared against independent geometry formulas (reciprocal estimates approximated by exact reciprocal before the original refinement, so not a cycle-accurate emulator). Each count is initialized test cases, including positive and rejected contacts.

| Pair | Cases | Maximum absolute output error |
|---|---:|---:|
| Box/box (0x61DB18) | 500 | 1.573e-6 (261 hits, 239 rejects) |
| Box/sphere (0x61A2B8) | 600 | 7.89e-6 |
| Sphere/sphere (0x619A70) | 600 | 9.98e-7 |
| Cylinder/sphere (0x619C90) | 600 | 2.16e-6 |

2,300 cases, no mismatches in independent formula comparison. These are source instruction-level comparisons, not full gameplay traces. Native box-cylinder and cylinder-cylinder were also executed, but have no complete independent formula parity yet.

Box/box: the previously documented 15-axis SAT and shared face-corner/separate edge witness rule is confirmed. Later tied candidate wins; in edge cases construct support edge endpoints in +halfaxis then -halfaxis order. B-face phase uses support of A opposite B→A reference, preserving zero tie. Degeneracy example: unit aligned boxes with centers (0,0,0) and (1.2,0,0) yield depth .79999995, normal (-1,0,0), pA=(1,1,-1), pB=(.20000005,1,-1) rather than a centroid. Native tests depth <=1e-5 at the outer pair caller.

Box/sphere: choose clamped closest point on box for external center, use normal from sphere to box and depth sphere radius minus distance; **both witnesses equal the sphere support point** for face/edge/corner paths. When sphere center is entirely within box, source chooses X axis instead of the closest face, with sign(0) choosing +X normal. For box half-extents (1,1,1), sphere radius .5 at (0,.8,0), native depth 1.5, normal (+1,0,0), both witnesses (.5,.8,0).

Sphere/sphere: overlap rA+rB-L, n=normalize(cA-cB) with fallback +Y if too close; pA=cA-rA*n and pB=cB+rB*n. Reject nonpositive overlap.

Cylinder/sphere: cylinder A local sphere-center (x,y,z), h=half-height at +0x50, R=radius +0x54, r=sphere radius, L=sqrt(x²+z²).

- Outer distance squared is max(0,abs(y)-h)²+max(0,L-R)². Native tests at 0x619DCC–0x619E8C; tangent can return valid with zero depth (outer caller rejects <=1e-5).
- If sphere center inside both, compare radial gap L-R vs axial gap abs(y)-h and choose closest exit surface (tie chooses cap).
- Cap: n=-sign(y)*cylinderY, depth=r+h-abs(y), pA=sphereCenter+n*(abs(y)-h), pB=sphereCenter+n*r.
- Side: n=-normalize(x,0,z) in local frame, depth=r+R-L, pA=sphereCenter+n*(L-R), pB=sphereCenter+n*r. For L<1e-5 use cylinder local +X as normal.
- Rim: closest point on finite cylinder cap-rim circle, n=(closest-sphereCenter)/distance, depth=r-distance, pA=closest, pB=sphereCenter+n*r.

## Box/cylinder and cylinder/cylinder outstanding geometry

Box/cylinder 0x61CEF0 runs three box-face tests (0x61CC40), cylinder axis test (0x61C9C8), closest-axis/box-region solver (0x61C468), then three box-edge versus cylinder-rim tests (0x61BCD0). With u=box face oriented from box toward cylinder, d=centerCylinder-centerBox, b=cylinder unit Y, t=abs(dot(u,b)), h=half-height, R=radius, face projection overlap = eFace+h*t+R*sqrt(1-t²)-abs(dot(d,u)). Cylinder support uses facing cap and radial direction cB-b*sign(dot(u,b))*h-normalize(u-b*dot(u,b))*R (degenerate skips radial term). Normal=-u; pB=support; pA=pB+u*overlap. Cylinder-axis candidate overlap=h+sum(abs(dot(u,boxAxes_i))*e_i)-abs(dot(d,u)), u oriented A→B along cylinder axis; pA box support corner, pB=pA-u*depth. The remaining region/rim stages are not yet independently implemented.

Cylinder/cylinder 0x61BA90 builds unit Y, center, axis*half-height and radius; 0x61B7B4 invokes 0x61B4C8 cross-axis/parallel test, 0x61B168 twice mirrored, 0x61ADD8 twice mirrored, then optionally 0x61AAC8 witness refinement. Native behavior has nonphysical edge cases: aligned identical unit cylinders, B=(1.2,0,0) returns depth2 and cap normal (0,-1,0), rather than radial depth .8. B=(0,.8,0) returned depth zero/zero normal, filtered by outer caller. Do not treat a generic convex hull or GJK as native numerical parity.

### Source-derived numeric fixtures

All dims 1; A centered at origin, rotations A=(15°,23°,9°), B=(-7°,9°,20°), matrix Rx*Ry*Rz, except aligned cases. Columns are depth, pA, pB, normal. The lab's box fixtures use the first two; cylinder fixtures are for future native curved-surface parity.

| Pair / B-center | depth | pA | pB | normal |
|---|---:|---|---|---|
| box-box (.8,.2,.9) | 1.34700859 | (-.10657659,.60243428,1.33293986) | (-.50671178,.37572783,.0668719) | (-.29705462,-.16830362,-.93991083) |
| box-box (1.2,1,.9) | .94864422 | (1.15590441,.95095718,.87153065) | same | (-.92812347,-.32155594,.18758637) |
| box-cylinder (.8,.2,.9) | 1.25712228 | (.67693049,.67832321,1.00896323) | (.18573368,.97782528,-.10879374) | (-.39073113,.23824419,-.88913941) |
| cylinder-cylinder (.8,.2,.9) | .13022238 | (.5849697,.82373542,.98958087) | same | (-.62124807,-.27151331,-.73507243) |
| aligned box-cylinder (1.2,0,0) | .79999995 | (1,-1,0) | (.20000005,-1,0) | (-1,0,0) |
| aligned box-cylinder (1.2,1.2,0) | .79999989 | (1,.99999988,.97979587) | (1,.20000005,.97979587) | (0,-.99999994,0) |
| aligned cylinder-cylinder (1.2,0,0) | 2 | (.20000005,-1,0) | same | (0,-1,0) |
| aligned cylinder-cylinder (1.2,1.2,0) | .20000005 | (.20000005,.20000005,0) | same | (-1,0,0) |

All three rotated box/box, box/cylinder and cylinder/cylinder reject B=(3,.2,.9). Source fixtures are generated synthetic data, not licensed asset geometry.
