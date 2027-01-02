# Native chase orientation — V11 reference

Evidence: owner's authenticated PS3 executable, reconstructed ELF SHA256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050. Investigation follows 0x2140D0–0x216114 and helpers. Equations are independent descriptions; executable/disassembly are not distributed.

## Contact gate

Let U=(0,1,0) be world up, Bx/By/Bz vehicle right/up/forward axes, V actual linear velocity, S=|V|. A denotes getter 0x544180; highly likely angular velocity (it is rotated from physics-local components by 0x6307A0 and crossed with a body lever arm at 0x214D20–40), but semantic field name is not independently confirmed.

At 0x552ED4 an integer contact count is retrieved; reset and increment verified at 0x5ABD18/0x5AC010. Camera 0x214B80–0x214C48 computes:

    targetG = clamp01(contactCount) * I(By.y > .2)
              * clamp01(1 - 120*(abs(A.y)-1.5))
    G += (targetG-G) * (targetG >= G ? .01 : .25)
    g = G < .05 ? 0 : G

G starts at 1; .01 rise/.25 fall confirmed in constructor 0x210840–0x210850 and recurrence 0xAD41C0. Thus stable ground orientation relinquishes quickly and returns slowly. A grounded upright car has gate target 1 absent extreme angular velocity; airborne or inverted has target 0. The cadence is not yet measured.

## Contact normal and two direction filters

Five-sample position history uses an offset pivot, not just visual chassis origin (0x21453C). Mean consecutive displacement D gets +.25*Bz when squared horizontal displacement <.1 (native displacement units; not m/s), 0x2145B8–0x21477C. A common branch estimates normal by:

    side = U × D
    D' = (D.x, abs(D.y), D.z)
    Nraw = D' × side
    N = normalize(.75*previousN + .25*Nraw)

0x21490C–0x2149EC also has a low-speed auxiliary-contact-vector correction that is not fully reduced. Next 0x214A04–0x214A90 constructs body/contact frame:

    right = normalize(horizontal(N × Bz))
    forwardBody = normalize(right × N)
    N = forwardBody × right

horizontal sets Y=0. For upright flat ground these reduce to body forward and world up.

The two persistent direction states +0x600/+0x630 are filtered with .0328 via 0xAD3B48 then normalized (0x214AEC, 0x214E00). The first target is forwardBody; second target is the projected corrected-pivot-displacement direction, including a special alternate movement correction not completely traced. At 0x214E20–0x214EA4:

    D1 = normalize(lerp(D1, forwardBody,.0328))
    D2 = normalize(lerp(D2, displacementDirection,.0328))
    chaseDirection = D1 if g >= .99
                     D2 if g <= .01
                     normalize(g*D1+(1-g)*D2) otherwise

Separate state +0x5D0 has .01 rise/.25 fall, initial value 1; target at 0x214A94–0x214B7C:

    steerWeightTarget = clamp01((S-10)*.1)
                        * clamp01((dot(forwardBody,V)/max(S,1)+.3)*5)

It modifies longitudinal pivot offset at 0x21448C–0x2144A4, not the contact gate.

## Signed drift and reverse

At 0x21531C–0x215468 default driftCam coefficient .3:

    lateral = dot(normalize(V), Bx)
    longitudinal = dot(normalize(V), Bz)
    angle = asin(clamp(lateral,-1,1))
    effectiveSpeed = S
    if longitudinal < 0:
      angle = signNonNegative(angle)*pi - angle
      effectiveSpeed = S * clamp01(1+longitudinal)
    target = wrapPi(.3*angle*clamp01((effectiveSpeed-10)*.05))
    driftState = wrapPi(driftState+.25*wrapPi(target-driftState))
    combinedYaw = orbitAngle + g*driftState

When S<10, target zero. signNonNegative(0)=+1, 0xAD4198. Straight reverse longitudinal=-1 suppresses the large potential slip angle; reverse handling should not simply negate movement yaw. Native asin is a polynomial approximation, so JS asin is an independent approximation. Wrap helper at 0xAD4738–0xAD486C confirmed.

## Analog orbit

0x213C90 helper reads analog channels x=0, y=1 and override action 0x6A:

    r = hypot(x,y)
    if r <= .05: angle=0; gain=0
    else:
       gain=clamp01((r-.05)*1.1) if y>-.25 else 1
       angle=-atan2(x,y)*gain

It approximates atan via u/(1+.28u²), quadrant corrected. Override shifts angle by ±pi and returns pi within deadzone. Probably rear-view; hardware binding unverified. 0x214FC4–0x214FDC subtracts relative chassis/chase angle times gain. Reducing gain resets/repositions D2 using compensating Y rotation (0x215004–0x215140). Additional return-angle state smoothing at 0x215144–0x215258 not fully reduced. Implementing the input helper alone is not exact orbit dynamics.

## Final common 3D assembly

0x608CC0 takes eye E, target T and up U and constructs camera-to-world columns:

    back = normalize(E-T)
    right = normalize(U × back)
    up = back × right
    matrix = [right,up,back,E] // homogeneous w=0,0,0,1

Thus local -Z is viewing direction, as in Three.js. 0xAD3DC4 is column-basis matrix multiplication. 0x201800 constructs base frame from eye=0, target=chaseDirection, up=worldUp; transforms local eye/target mounts through it, adds supplied pivot P. 0x201940 then creates actual look-at:

    basis = lookAt(0,chaseDirection,U).rotation
    E0=P+basis*eLocal
    T0=P+basis*tLocal
    M0=lookAt(E0,T0,U)

Positive local Z eye offset is behind, negative target Z ahead. Effective pivot and native speed/periscope mount adjustments still need tracing.

At 0x215C04–0x215C84 axis-angle helper 0xA9DF98 rotates the entire assembled camera around N through pivot P:

    R=rotation_about_axis(N,combinedYaw)
    E1=P+R*(E0-P)
    basis1=R*M0.rotation

Standard active right-handed rotation (+Y rotates +Z toward +X). The matrix translation is temporarily relative to the pivot (homogeneous w=0); pivot then restored, not double-added. At 0x215C88–0x215CC0:

    rightFinal=normalize(horizontal(basis1.right))
    backFinal=basis1.back
    upFinal=backFinal × rightFinal

No explicit re-normalization/reprojection of back here. Tilted contact frame can yield slightly nonorthonormal matrix; flat ground is ordinary upright look-at. Do not arbitrarily lean the view with chassis roll.

0x216024–0x216040 lastly postmultiplies local XY-plane rotation (local Z roll) by -cameraState660. Target derives from chassis tilt around the forward axis, speed, sparse vehicle p315/p317 and +/-p316 clamp (0x207598); constructor 0x20802C sets smoothing from RollCatchUpRate. PS3 defaults p315,p316,p317=0 (0x580EB4–DC, r9 zero at 0x580A18). Do not assume donor overrides, not inspected here. Adaptive noise, effect-chain and obstruction callbacks 0x215CC4–0x216020 not completely reduced; can alter translation/lens.

## Verification

test_basis.py compares an independent interpretation of the SIMD lane permutations in 0x608CC0 with the vector formula on 10,001 seeded nondegenerate inputs. Ideal reciprocal square root, not hardware VMX estimate. Max component discrepancy 1.11e-15; orthogonality error 6.66e-16. Confirms column order, cross-product order and look direction; does not validate entire moving camera. No reference telemetry yet.

## Safe flat-ground browser adaptation

- Use U as normal with By=U. If browser has true airborne/contact flag, use actual count/proxy and asymmetric G; otherwise explicitly hold grounded G=1. Don't invent terrain normals. Map actual yaw rate into A.y provisionally only if units checked.
- Apply two direction filters, exact reverse-suppression and wrapped drift yaw. On upright ground with g=1, D2 is immaterial.
- Construct native eye and target offsets through column frame and rotate full rig through pivot, not only eye; retain V9 ground-anchor correction as independent mount adapter until native hierarchy mapped.
- Use orbit gain/deadzone and explicit lookback, preserving camera state; exact return behavior remains incomplete.
- Keep current obstruction fallback and no arbitrary bank; verify donor roll parameters first. Preserve V10 for direct comparison.
- Log contact state, D1/D2 direction, effective drift speed, signed angle and final basis. Do not claim the complete retail solver; still missing special normal/direction inputs, pivot hierarchy, update cadence, exact orbit return and effect/collision adapter.

