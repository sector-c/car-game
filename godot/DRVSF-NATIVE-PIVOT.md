# Chase pivot, local mounts, ground input and analog return

Follow-up to the orientation study, using authenticated PS3 ELF SHA-256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050. No source assets/disassembly included.

## Correction to the prior contact equation

Rechecked the raw constants and their effective addresses: 0x213FF0+0x18 = 0x214008 = 0.5; 120 is at +0x10. The contact gate target is **clamp01(contactCount) * I(chassisUp.y>.2) * clamp01(1-.5*(abs(A.y)-1.5))**, not 120 times yaw excess. Thus at A.y 1.5, 2.5, 3.5, weight is 1, .5, 0 respectively. Rise .01/fall .25, cutoff .05 unchanged. A is the likely angular-velocity getter 0x544180. V11 candidate/reference should correct this before integration.

## Ordinary chase mounts and signs (modeBlend=0)

Camera index 0x11 in 0x5AECD0/0x5AEF50 packs p300/301/302 and p303/304/305 directly in x,y,z order, homogeneous w=1. Source matrix uses **Y up and positive local Z behind the camera target**. The native source-view axis points along local negative Z. No additional fixed .30 m height offset is present in the ordinary native mount equations. Visual mesh/CoG mapping may need a separate adapter; do not move the native reference offsets to hide it.

From 0x214418–0x21455C:

    hTarget = p601*(1 - previousSteeringWeight)
                 * clamp(dot(bodyForward,V)*.05,-1,+1)
    h += .05*(hTarget-h)
    P = rawPosition + bodyUp*p599 + bodyForward*(p598+h)

An internal mode-blend state +0x6c8 scales this correction by (1-modeBlend). It changes by .033 per native update and has a 30-update delay on disabling (0x2141B4–0x214228). The specific mode flag +0x204 is not yet named; don't assume this is normal look-back. For ordinary camera mount calculations keep it zero.

The previous steering weight is from the separately filtered target described in the prior report, not the contact gate g. Confirmed constructor values p598=0, p599=0, p600=1, p601=1.5 (0x581DF0–0x581E10); actual donor sparse overrides p598/p599 not examined in this follow-up. Prior V9 extracted donor p301,302,304,305,600,601; p599 adapter cancellation is noted there but actual per-donor p598/599 not present in repo sourceMount function.

At 0x21576C–0x21584C the native eye Z offset is:

    eyeZ = p302 - p600*clamp01(filteredSpeed)
                  + h*dot(rotatedChaseDirection,bodyForward)

where filteredSpeed is the native FOV normalized velocity state +0x6ac, using |V|/p311 and .1 rates (confirmed 0x207900). **Sign correction for V9/V10:** p600 is a subtraction; a positive p600 reduces the positive rear distance, so faster speed pulls the baseline eye closer, not farther. Physical boost effect is separate and can pull back. The +h dot product compensates for movement of the pivot, so when the chase direction aligns with the vehicle and modeBlend=0, h moves focus forward while eye remains invariant to h; it does not simply pull the entire camera in the same direction.

The target is ordinary (p303,p304,p305) before controller adjustments. At 0x215A1C–0x215B48 camera +0x690 multiplies p555,p556,p557,p558 and adds to eye Y, eye Z, target Y, target Z respectively. Its target from 0x207230 is:

    controllerPitch = (1-clamp01(axis0²))*clamp01(axis1)

filtered with coefficient .1 at +0x698. Alternate trailer-specific targets at 0x2079F0/0x215584 are outside this ordinary path.

## Acceleration and spatial bob

0x215850–0x2159EC differentiates V using the literal interval .00833333377 (1/120 s). This is stronger cadence evidence than just the script update rate, although runtime scheduler cadence is still not independently measured.

    A_target = (V - V_previous) / .00833333377
    A_filtered += .015*(A_target - A_filtered)
    k = -.01*A_filtered.y
    eyeY = p301 + (k>=0 ? 3*k : k)

When g>=.75 the native code additionally adds max(0,noise*1.5)*speed to A_target.y before filtering. Noise sampler 0x537898→0x5370F0 is 2D gradient noise at .2*world X/Z (with one octave requested here); its table is runtime data, not recovered. The literal octave multiplier/frequency scale inputs are 2.17/.3725 but one octave doesn't need subsequent scaling. Do not mislabel spatial noise as terrain elevation. For a clean browser test, use zero noise, not arbitrary head-bob.

## Rear reference and actual low-speed terrain contact

D2 does **not** simply follow the average movement direction. At 0x214C4C–0x214C94:

    D2Target = normalize(projectOntoPlane(rawPosition - previousRearReference,N))
    previousRearReference = rawPosition - p302*chaseDirection

The update at 0x214EB8–0x214EE8 proves the anchor is behind the raw position, not the previous pivot. The apparent rotational velocity at a lever arm is also computed, but a subsequent literal zero multiplies the difference before blending at 0x214DB0–0x214DCC. Therefore the common retail D2 target is exactly that rear-reference direction, with later explicit orbit reposition/reset exceptions.

At 0x214880–0x21490C special vehicle data 0x11a4 is looked up; when contact count 0x58550C exceeds 2, 0x5923D0 returns normalized sum of qualifying wheel-contact vectors (contact records' +0x30 vectors, excluding invalid contacts and material/index -2). On low speed <3 and this vector's Y>.7, 0x214958–0x2149EC adds a correction before normalizing:

    NrawMixed += (contactNormal - NrawMixed)*.1*(1-S/3)

This is the exact auxiliary low-speed weighting in the prior contact-frame study. Above 3 it is skipped. Flat ground with contactNormal=(0,1,0) has no need for an invented predictive terrain ray. The main history normal and physical contact/rotation gate still apply.

**Periscope caveat:** script contains terrain-check settings, but native Lua binding 0x24DCF0–0x24DE30 validates vehicle argument 3 and optional controller argument 5 without reading argument 4 (the settings table). Native global defaults are read in the constructor (0x207F7C–0x208040), but that path consumes FovPos/FovNeg/Turn/Roll only; the main drift path consumes the drift field. Direct global-reference scan did not establish a consumer for the named periscope terrain height settings in the normal path. Therefore do not claim that the original continuously raycasts 32.5 m ahead or invent a ramp-height adjustment. This negative finding is limited to the traced common camera path, not proof there is no terrain/collision interaction elsewhere.

## Exact common orbit return branch

Input yaw/gain helper documented previously. Native uses a second wrapped relative angle between current chase direction and the body (dot with bodyRight/bodyForward followed by 0xAD43B8 atan approximation). Let k be this angle, g0 the last analog gain, g new gain, rawYaw the helper output.

    target = rawYaw - k*clamp01(g) if g>0, else rawYaw
    if 0<g<g0 and g0>.05:
      correction=k*(g/g0-1)*.25*g
      D2=rotateY(chaseDirection,correction)
      previousRearReference=rawPosition-p302*D2
    else if g==0 and g0>.05:
      correction=-.25*k
      D2=bodyForward
      previousRearReference=rawPosition-p302*D2
    else: correction=0

At 0x215144–0x215258, using persistent orbit angle a and returnWeight H:

    d = wrapPi(a-target)
    if abs(d*(1-H))>.5: a=target
    else if stickRadius²<=.0025 and !override:
       if abs(a)>1e-5: perform wrapped lerp toward target twice with .1
    else:
       wrapped lerp toward target with .1*(1-.95*H)
    H = clamp01(H-.015+.5*abs(wrapPi(a-previousA)))
    frameOrbit = a
    storedOrbit = wrapPi(a-correction)

The compensating yaw is subtracted from next state after frameOrbit is captured (0x2152BC–0x215318). Consequently centering is not a single exponential lerp and can snap across large errors. The executable uses native atan/rsqrt approximation; independent JS implementation uses the observed rational atan approximation and normal unit math.

## Verification and next practical steps

The independently expressed reference module native-pivot-reference.mjs and check-native-pivot-reference.mjs pass explicit contact, steering, pivot, local-mount, acceleration, rear direction and orbit return fixtures; 1,001 aligned samples also verify cancellation of speed-pivot translation on eye position. No original data assets included. Prior exact look-at basis test covered 10,001 random vector inputs. These math tests establish formula consistency and signs; only the look-at helper was independently instruction-evaluated in that earlier pass. They are not a whole-game parity result.

For upright browser compare: use raw ground-model origin with explicit native-anchor adaptation, p598/p599 default or actual owned donor offsets, flat N, measured ground/air and angular state if available, normalized velocity, and the recovered mount/pivot/orbit formulas. Do not add arbitrary speed pullback or static height. Leave gradient noise at zero for calibration. Native vehicle mesh-to-CoG mapping, donor offsets, special camera mode flag, terrain across actual banked roads, exact runtime step scheduling, and the post-effect/obstruction callback chain are outstanding. No GitHub or Site changes made.

