# Native articulated-body recursion and asset configuration (V16)

The supplied PS3 executable SHA256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050 was used to recover source instructions. This expands [prior joint-limit and scheduling findings](DRVSF-NATIVE-ARTICULATION.md); no original code/asset dumps included.

## Complete ordinary tree impulse recursion

Let J swap the two 3-vector blocks, and I=J*Iphysical (runtime spatial inertia convention). S is joint motion subspace, T source upward spatial transform [[R,0],[cross(t)R,R]] in runtime block ordering, U=I*S, D=Sᵀ J U, B=S/D.

- 0x6334D8 postorder inertia reduction (including 0xC04040 transform): parent inertia increment T*(I−U*(J U)ᵀ/D)*T⁻¹.
- 0x62D810 inward force p += T*(p_child−U*(J B)ᵀ p_child+U*tau/D).
- 0x62D1C0→0xC03380 root acceleration solve(I,−p), actual pivoted 6×6 linear solve (threshold1e-5).
- Child inherited acceleration a=T⁻¹*a_parent, qResponse=tau/D−(J B)ᵀ(p_child+I*a), a_child=a+S*qResponse (0x62D1C0). Source p is negative external force/impulse convention.
- Actual mode1 disables per-link +0x20==0, unlike mode0 probe; 0x62DEF0 traverses ancestor/outward, accumulates velocity (clamp scalar -100..100) and reconstructs full link velocity via 0x62CEE0. Source type1 revolute axis first, type2 prismatic axis second.

Source numerical verification using restricted PPC/VMX interpreter with actual 6×6 pivot and transform instructions: 20 valid random spatial inertia fixtures (U etc max 2.48e-6, reduced inertia 8.17e-6, inward force 5.68e-7, qResponse 2.56e-7, outward accel 6.61e-7). 30 synthetic one-joint and 30 two-joint chains actual native mode0 matched independent dense generalized mass solve to 1.30e-7 and 6.37e-8 max generalized error. Actual mode1 apply traversal 10 one-joint and 10 two-joint chains (enabled links, zero initial velocity) matched 5.64e-8 and 1.90e-7 respectively. **80 complete native tree comparisons**, plus 20 spatial-inertia fixtures. The included standalone JS implementation uses conventional angular/linear motion and moment/force ordering, mathematically equivalent tree reduction, 1,000 additional independent random dense-solve comparisons (max error 6.55e-15), two native output fixtures and coupled contact-space adapter tests. Not full game runtime parity.

## Actual authored vehicle data

The same decoded UPVH archive SHA256 e388bbbc22af58c57e522fdd1ced8bd54071f715a54e755fc8f2e51c16c63d43 was reverified. All 150 base records: 2,616 joint descriptors, 3,462 body transform/mass records, all indices valid and all referenced. 1,992 category1 body-part joints and 624 category2 wheel descriptors. Axis squared-length error max 4.52e-7. Every primary mass/inertia tuple finite positive. Secondary alternate tuple all zero in 3,461 records, nonzero in one. No part enum 0x75/0x78 in this spool, so prismatic support is established by source rather than by a deployed vehicle in this dataset. Run tools/drvsf/audit_articulation_tables.py locally with the decoded spool. No raw archive values distributed.

UPVH layout: after header +0x60 and part descriptors count(+0x10)*0x50, 0x30-byte joint array with count byte +0x2A, then 0xB0-byte transform/mass array count byte +0x2B. Joint descriptor +0 is pivot vector, +0x10 axis, +0x20/+0x24 authored parameters. Signed part descriptor+0x1C indexes joint array, +0x1E indexes body table. 0x58B900–928 resolves the joint; 0x58BA84–AD8 reads transform; 0x58BEFC calls 0x63C068 for parent/child articulation. Code 0x75 or0x78 → prismatic2, otherwise revolute1 in that constructor. Exact eligibility/frame construction not fully decoded for every runtime actor category.

**Mass/inertia**: 0x58B810→0x588BC0 creates actor, passing 0xB0 record; 0x588F50–A0 reads +0x40 normally, +0x90 for alternate state. XYZ principal angular inertia goes through 0x640960→0x640A80–AEC to link+0x3B0; W is actual mass via 0x6407E8 to +0x3BC. 0x633DA0 creates swapped spatial inertia blocks [[0,mI],[diag(Ixyz),0]]. This means no need to infer these retail masses from the render meshes.

**Joint defaults** as recovered from 0xBEEAF0 (lower,upper,q,offset), part enum:
- 0 (-.7696902,-.62831855,-.7696902,0)
- 0x21/22 (-.07853982,.07853982,-.70685834,-.70685834)
- 0x23/24 (-.03141593,.12566371,-.75398225,-.75398225)
- 0x27 (-2π,2π,0,0); 0x74 (0,π/2,0,0).
- Other mode0 (0,0,0,0), mode1 (-.7696902,.56548673,-.7696902,0).
- Role1 override ±.5, q/offset0, stiffness5000 damping50; role2 ±.005, q=offset=-.76183629, coefficients20/.1/.5/.2. Role3 revolute can override upper limit with descriptor+0x20 and stiffness with +0x24, clamp q between limits+offset; some codes also override separate coefficient to 2. Runtime setters 0x58C0C8/0x58C0DC limits, 0x58C0EC q, 0x58C0F8 offset. Frame constructs orthogonal third axis through double cross, reference chosen with dot threshold, non-role1 revolute frame has -π/4 alignment rotation; complete coordinate parity remains unverified.

0xBEE960 defaults in order stiffness +0x3C8, damping +0x3CC, velocity-derived coefficient +0x3C4, restitution +0x1C:
0=(20,9,.5,.2), 4=(24,1,2,.2), 5=(15,8,.1,.2), 0x21/22=(3000,90,.5,.2), 0x23/24=(4000,90,.1,.4), others=(0,9,1.5,.2). Source force 0x634FC0/0x635014 adds (q−offset)*stiffness + qdot*damping in its negative-force convention; physical restoring torque is opposite. +0x3C4 separately at 0x634D48 calculates parent-derived local spatial point velocity w, ignores norm≤10, c=coef*(1−10/|w|)*dot(w,link[300]), returns c*abs(c); exact frame unresolved, not dry friction. Native limit solver remains as documented in previous note.

## Our models and test bench

Reusable articulated-impulse.js, articulated-contact.js and synthetic bench implement coupled articulated effective inertia with ordinary native contact law, revolute/prismatic joints, fixed/free root, spring/damping, scalar limits and 120 Hz integration. The interactive test has synthetic part geometry and a finite 80 kg striker, not an actual retail car. Source output fixtures for revolute and revolute+prismatic match JS within 3e-6. Browser observed fixed-root hinge impulse 53 N·s with ~35° excursion and free-root slider 114 N·s, root gaining 0.10 m/s. All original eleven models remain unchanged in Driving Lab V16; body/glass render meshes remain rigid and separate wheel anchors already exist. Actual detach/hinge functionality requires independent per-part geometry/pivots, validated mass and frame choices on original Carkit models. No need to remodel cars. Remaining full retail implementation work includes exact asset-specific joint frame initialization, full ordinary continuous world forces, optional disabling/damage/detachment, scene material tags and matched game playback. Do not label the whole vehicle/world controller complete merely because the core recursion is recovered.
