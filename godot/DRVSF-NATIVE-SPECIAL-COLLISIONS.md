# Retail special collision branches

Source: owner-supplied decoded PS3 ELF SHA-256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050. These are statically traced instructions, not retail gameplay telemetry. Enum descriptions are our labels.

## Motion states and per-body response

The 224-byte body record has inverse mass +0xd0, motion state +0xd4 and previous state +0xdc. State setter 0x62e700 stores old and new state at 0x62e754–75c. State101 (0x65) refreshes active membership and preserves velocity/angular momentum. States110 (0x6e) and140 (0x8c) zero both and set different low flags. State120 (0x78) also zeros velocity/angular momentum and stores previous state; wake restores prior state. State150 (0x96) sets the same low flags as101 while preserving momentum; state160 (0xa0) sets the non-active flags without explicitly zeroing velocity in this routine. These are motion states, NOT material IDs.

0x62fcd0–fd7c gate effective mass calculation:
- effectiveState = state ==120 ? previousState : state.
- Include A if A.effectiveState ==101 OR (A.effectiveState ==150 AND B.effectiveState !=101), symmetrically for B.
- Excluded body uses zero inverse mass and rotational inertia; even included body uses zero rotational term if effective inverse mass <=1e-5 (0x62fd90/fe50; literal at 0x62fb20).
- For ordinary actors, Kbody = effectiveInvMass * I - cross(r) * contactBasisRotatedInvInertia * cross(r) (0x62ff20–630030, second body 0x6300b8–1cc). The two body matrices are multiplied by independent packet+0x184/+0x2c4 factors, then summed (0x63023c–2e0). Factors default to one in dispatcher (0x630ce0–d48). Then ordinary coupled impulse solve.

Separate application guards AFTER wake (0x62eea8–ef80):
- apply A if byte packet+0x190 is nonzero AND (A.state==101 OR (A.state==150 AND B.state in {110,140,150,160})); B mirrored and byte +0x2d0.
- Body A/B impulse multiplied by corresponding independent factor +0x184/+0x2c4 (0x62ef94–efac). Signed world-space point-impulse write-back updates velocity and angular momentum 0x62f094–f0ac and 0x62f378–f390. Suppressed body writes zero packet deltas.
- K inclusion and actual apply guards are NOT identical in some sleeping cases. Ordinary two 101 bodies with unit factors have equal-opposite impulses. 101 vs150 is explicitly asymmetric.

Sleep/wake: 0x630b44–b98 sets packet+0x310 if raw normal velocity nonnegative, and packet+0x311 if raw normal velocity negative but greater than negative weak-contact threshold. World+0x940 = 4*sqrt(.02*length(worldConfigVector)) (0x6386d0–7734; literals at 0x638380/84). World+0x930 stores that vector, likely gravity but exact runtime value unverified. 0x62ed60–edd8 skips waking only if +0x311 set, both masses <=1000 and neither raw state160. Zero inverse mass maps to max float. Otherwise restores saved state for sleepers and resets ordinary actor counters +0x9c=0/+0xa0=5, or articulated wake walker 0x62eb7c/0x62eab0 iterates 1008-byte link records.

Vehicle controller 0x592c34 selects mode0→state101, mode1→state150, and mode2→sleep, preserving previous controller mode. 0x592eb0 tracks motion/control flags: upon activity restore prior mode; inactivity counter over 1.0 (increments 1/120 per invocation; constants 0x592e9c) may select mode2 for ordinary body. 0x5b3af4 explicit external impulse also restores previous mode before applying point impulse. Exact enum names and gameplay LOD policy are not established.

## Articulated body representation type2

0x630038–a0 and 0x6301d0–238 call 0x62f670 when actor+0x30==2, instead of ordinary body inverse inertia. 0x62c204 finds matching 1008-byte link record. 0x62f670 builds generalized contact Jacobian with three impulse directions, each transformed into two 3-vector blocks, then calls articulated solver 0x62def0 for each unit direction (0x62f9d0, fa28, fa7c); projections give three response-matrix columns. 0x62def0 walks parent/child records and calls 0x62d810/0x62d1c0 for inward/outward passes. Exact internal link constraints still undecoded. Write-back uses contact packet's generalized matrices, calls 0x62e248, then captures root velocity/momentum differences (0x62f0b4–268, mirrored 0x62f398 onward). If generalized impulse component magnitude reaches 1,000,000, 0x62e248 scales both vectors by 1,000,000 divided by sum of their lengths before solving (literal at 0x62e200, instructions 0x62e384–468). This is compound articulated response, not independent rigid panels.

## Actual game pre-solve callback and directional response matrix

0x1698a4 sets world+0x2c8 through 0x63a648 with descriptor 0xF95EA8→0x1c47f8; post-solve separately set 0x9c3b4 via 0x63a650 with descriptor 0xF93050→0x0b4570. Dispatcher 0x630d64–db0 calls pre-solve when either actor+0x34 nonzero. Return4 continues physical solve, others skip. Callback can select alternate packet through +0x314, initialized -1 at 0x630d50–5c. Nonnegative selects alternate packet (0x630db4–c4). 0x1c47f8 calls 0x585628, which returns5 to cancel some pairs. Actor type field+0x40 and game object classification 0x1bd690 used here are separate from material ID.

0x585744–7c8 qualifying vehicle condition = object classification6 and actor type in {1,9,10,4,5,7,8}. 0x5857e8–85864 checks per-body root shape flag. Starts true for qualifying vehicle; if compound shape count>1 and first shape key differs from actual packet+0x18c/+0x2cc, clears root flag. Both root flags true bypass alternative geometry branch at 0x585f30.

Observed overrides:
- 0x5858a0–c8 cancels specified qualifying vehicle contact against material29 (Kerb_Vertical), NOT blanket curb exclusion.
- 0x585990–ae0 copies packet for particular orientation/part count branch, changes combined blend to .2 and restitution to .15*clamp(.05*|linearVelocity|,0,1). Friction separately computed at 0x5859c8–a88, not yet resolved. Separate game object category9 branch (NOT material ID9) 0x585afc–b30 sets friction .85, restitution .1, blend1.
- 0x585cb4–e40 qualifies non-root articulated vehicle links: if link predicate 0x63d9d4 false (link record+0x20!=1) and opposing body qualifies, disables other body's impulse apply flag; if true multiplies own response scale by mass(link)/mass(ownerVehicleRoot). Mass getter 0x639c20. Exact semantic joint label unknown.
- 0x585e48–f30 retrieves per-vehicle scalar+0x504 default1 (0x54e118/0x54e778), category+0x5fc and override+0x600 when not16. Uses independent directional 24×24 response matrix at manager+0x7610, 96 bytes/row. Side A scale = A.scalar504*matrix[A.category][B.category], B corresponding reverse. Writes alternate packet+0x184/+0x2c4 at 0x586854–58 or 0x58691c–24.
- Second 24×24 matrix at +0x7f10 is used in damage code (0x5a1dac–b8), not impulse.
- Constructor initializes both matrices all ones (0x5b0608–67c), then adjusts via 0x5b0060 and 0x5aff78. Inputs at 0x5b06a4: (.5,.75,.75,2,1.5,1.5); 0x5b06dc: (.75,.75,.75,1,.5,.5,1,1,1,1,1,1). Physical constructor defaults (zero-based category IDs; see management names below): {1,4,13}→{3,17,18,19} .5; reverse 2. (17,3),(3,18),(17,18),(20,1),(21,1),(22,1),(23,1) .75; reverse first three and (1,20),(1,21),(1,23) 4/3; (23,22),(1,22) 2. All other entries1. Values calculated by scalar decoder of constructor store instructions, not observed runtime. Runtime mutators at 0x529c8, 0x54364, 0x543dc alter parameters, so these are constructor defaults.

## CarRough material 22

0x585f30–586010 reached for qualifying vehicle pair with at least one non-root shape contact. Both root flags true skips this geometry-rebuild path. Retrieves center linear velocities from 0x624c80 (body+0x40), subtracts VA from VB, retrieves centers from 0x61ea64 (body+0x30). For ordinary shapes:
    relativeLinear = VB - VA
    normalSpeedFactor = 1
    candidateNormal = normalize(originalNormal + .01 * relativeLinear)

If either packet material is22 (CarRough), 0x585fc8–6010 sets:
    relativeLinear = zero
    normalSpeedFactor = .5
    forceRebuild = true
    candidateNormal = normalize(originalNormal)

Multiply relative linear by .01 at 0x586048 (literal 0x5855c0), add original normal 0x58607c, normalize 0x58610c–128. Shape flag-dependent subsequent branches can further modify normal and point (0x586134–6710). Thus candidate is not always final. Rough flag alone forces rebuild even if no later geometry modifications needed. 0x58671c–680c builds revised packet with derived point, two actor center arms, selected normal, original separation/material IDs/part keys, and calls ordinary packet constructor 0x630858. If rebuilt raw normal velocity is nonnegative, returns5 (0x586810–81c). Otherwise 0x586824–84c multiplies rebuilt **normal relative velocity** by normalSpeedFactor (.5 for rough, 1 for ordinary). Tangential velocities and original separation bias are not globally halved. Side response scalars stored 0x586854–58. Thus CarRough is not merely .65/.84/1 material coefficients: it is a narrow game-level pre-solve contact correction for qualifying compound vehicle pair.

Remaining: precise all-shape flag-dependent point/normal adjustments, game object/category names, runtime actor setup and coupled articulated joint formulas. Use these findings in a separate comparison experiment; do not assume category assignments or exact runtime parity. Original retail playback has not been run.

### Management category names recovered from enum registration

The directional response matrix is keyed by **gameplay management category**, not body material, chassis size or vehicle make. The Lua enum registration at 0x238EBC–0x238ED0 passes static table 0xCD8790 to 0x27C49C. Getter 0x23C9C8–D4 reads the same actor field +0x5FC and converts it through that table. Decoded table:
 
| Category | Retail name |
|---:|---|
| 0 | None |
| 1 | TrafficSystem |
| 2 | Script |
| 3 | Orphan |
| 4 | InterestingVehicle |
| 5 | VehicleLauncher |
| 6 | VehiclePossessor |
| 7 | Cutscene |
| 8 | Replay |
| 10 | TrafficEvents |
| 12 | GetawayManager |
| 13 | PatrollingVehicleManager |
| 14 | ChaseManager |
| 15 | NoFixedAbode |

0x5582B4 changes the current management category and clears override to 16. 0x5639D4 is the direct setter for the override +0x600: many calls pass 16 (reset); others explicitly pass 17–23 during gameplay (e.g. 0x45058→20, 0x46B68→21, 0x46C18→22, 0x47C6C→23). Those override names are not in the above Lua table. Therefore the source confirms a deliberately biased response between ordinary traffic/interesting/patrolling vehicles and orphan or override categories. Do not equate Orphan with player or interpret all such categories as NPC/player without verifying their controller transitions. 
