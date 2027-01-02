# Native contact scheduling and articulated joints

The owner-supplied PS3 executable, SHA256 9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050, establishes these control-flow, scalar and matrix operations. Source-level research, not retail timing measurement. No native assets/code distributed.

## Contact scheduler

Retail physics wrapper constructor 0xBDE7B0–E4 supplies config+0x30 literal 0x3C088889 = 1/120 second; physics world copies it to world+4 at 0x638684. 0x639150 accumulates input elapsed time into world+8 and executes fixed steps while accumulator >= dt, subtracting dt at 0x6392DC–F4.

Each step:
1. Dispatch broadphase/contact jobs through 0x6323E0.
2. Process separate actor/world path 0x633138.
3. Flush both alternating contact buffers (0x63927C–BC).
4. Advance rigid-body state at dt (0x637310) and refresh (0x639058).

0x631658 enqueues up to 15 pair-collision records, flips buffer and drains other via 0x631450. Results stride 80 bytes, request metadata stride20. Loops results then resets count; excludes material ID, stale actor revisions, zero contact count; mode 2 alone invokes ordinary physical solve. Other modes callback-only. Actor/world path 0x633138 batches up to 20 results of stride80, invokes one physical contact solve per eligible record. Alternate sync vs batched callback selected by global flag 0x1B87750. These are job batches, **not iterative solver passes**. No fixed four-iteration PPU convergence loop was found; this does not establish the internal SPU narrowphase iteration count.

Our V15 two samples in existing 60 Hz movement approximates the 120 Hz world cadence. It is not the retail world integration order; the game computes contacts before each authoritative world integration step. Our 60 Hz driver and 240 Hz suspension remain independent adapters.

## Articulated joint limit and motion integration

The linked-body solver is separate from ordinary 224-byte rigid body response (see DRVSF-NATIVE-SPECIAL-COLLISIONS.md). 1008-byte link records have type +0 (0 root/none, 1 revolute, 2 prismatic); coordinate q +8, velocity v +0xC; lower/upper limits +0x14/+0x18, restitution e +0x1C, reference offset +0x24. 0x62AF20 establishes type 1 trigonometric rotation (0x62B180 onward) and type 2 linear translation (0x62AF60 onward), both negating coordinate internally.

Exact scalar joint-limit logic at 0x635638: check lower, then upper, ignoring ±FLT_MAX sentinels. Define s=-1 lower, +1 upper; d=s*(q-offset-bound). If d>0:
- q -= s*min(d,.01), 0x635748–7F4.
- If s*v>0 (moving farther outside) and s*v<.05, directly set v=clamp(-e*v,-100,100), propagated through 0x62CEE0.
- Otherwise desired deltaV=-(1+e)*v. Clear generalized-force vectors, probe articulated response with unit input via 0x62DEF0(...,1,mode0,flag0), divide desired deltaV by resulting scalar link+0x10; if |impulse|<1e6 apply using a second 0x62DEF0(...,impulse,mode1,flag0).

Literals at 0x63560C: -1,0,.01,.05,100,-100,1,1e6. Joint type1 with both bounds unbounded wraps q to signed remainder modulo 2π (0x635840–8A0). 0x635918 walks links, applies limit rules and rebuilds transforms and inertia. Integration at 0x635AAC–ADC: q_new=q+v*dt+.5*a*dt², v_new=clamp(v+a*dt,-100,100). Then updates local transforms and world body link and final post-order rebuild via 0x6334D8.

## Spatial inertia projection

0x6334D8 constructs four spatial inertia 3×3 blocks at link+0x1A0/+0x1D0/+0x200/+0x230. Joint axis vectors S0=+0x280,S1=+0x290. 0x6336EC–7D8 computes U=(U0,U1)=I*S at +0x340/+0x350. 0x6337DC–898 uses D=dot(U0,S1)+dot(U1,S0) (swapped order), caches invD=1/D +0x380 and S0/D,S1/D +0x360/+0x370.

Upward impulse transfer 0x62D974–DD18 projects P=(p0,p1)-U*(dot(p0,S1/D)+dot(p1,S0/D)), adds to parent then transforms via link+0x160..190 and cross(translation,parentP) moment shift. Downward root spatial solve 0x62D234–34C calls actual 6×6 pivoted linear solve 0xC03380 (partial pivot max abs, singular threshold1e-5 at 0xC03364). Other scalar root/link calculation 0x62D354–410: qResponse=tau*invD-dot(p0,S1/D)-dot(p1,S0/D), stored +0x10; scales axis by qResponse to form +0x2A0/+0x2B0. 0x62D810 suppresses projection if both generalized-force vector squared norms below 1.00000011e-6 (0x62D7B0).

This confirms articulated inertia reduction and joint projection rather than independent detached rigid panel impulses, plus scalar limits. Runtime exact link configuration/constraint definitions and fully verified coupled inward/outward solver remain outstanding. The V15 browser keeps all rigid-body colliders attached to the primary vehicle, with tyre cylinders following steering/ride; it does not simulate articulated links or breakaway parts.
