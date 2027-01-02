# Driver: San Francisco — contact geometry recovery

Source examined: supplied PS3 decoded PPU executable, SHA256 `9c6d72af64ae67dfa0d09657c5dee669ceb17aa7ee215b914e1bd544187a5050`. Addresses below are runtime virtual addresses, not file offsets. Verified by following scalar and vector loads, stores, branches, and calls in the executable. This is source-level recovery, not a runtime gameplay telemetry comparison.

## 1. Collision shape records and result payload

The body-body contact query at `0x61E0BC` composes each object's world-space 4x4 transform with each collision part's local transform (four vectors at offsets +0x00, +0x10, +0x20 and +0x30 in the part). A compound wrapper has its first part at +0x10, byte at +0x0C for part count and u32 at +0x04 giving the end boundary relative to +0x10. Each collision part has:

| offset | size | identified purpose |
|---|---:|---|
| +0x00..+0x3F | 64 | four-column local transform |
| +0x40 | 4 | byte stride to the following part |
| +0x44 | 1 | shape type |
| +0x45 | 1 | material ID |
| +0x46 | 2 | collision flags |
| +0x50 (type 0) | 16 | three box half extents packed in vector; fourth lane not a fourth spatial dimension |
| +0x50 (type 2) | 4 | sphere radius |
| +0x50/+0x54 (type 1) | 8 | cylinder half axial extent and radius |

The count interpretation is inferred from comparison and iteration, not an original header definition: the first entry is queried as a preliminary shape; when count >1 the loop skips first entry (stride +0x40) to check the remaining children. One entry appears to be a broad collision proxy rather than a final detailed part in a multi-shape object. The initial preliminary shape test must succeed; otherwise contact is rejected (`0x61E354..368`). When either object has more than one detail part, the query examines every detail pair using actual transforms (`0x61E3C0..6E8`) and returns just **one** winning candidate. Scalar +0x34 starts at 0, and the candidate with strictly *greater* returned overlap than current winner replaces it (`0x61E674..6B8`). This selects greatest penetration across candidate child pairs, not first intersection or clipped intersection centroid. A single detailed part on each body can follow the direct preliminary result without the nested loop.

Result format:

| result offset | meaning |
|---|---|
| +0x00 | witness point on/for body A, expressed as world offset from its center/translation after query |
| +0x10 | witness point on/for body B, expressed as world offset from its center/translation after query |
| +0x20 | contact normal, directed from B toward A in verified sphere case |
| +0x30 | valid contact indicator (1 = valid body pair) |
| +0x34 | positive penetration/overlap scalar |
| +0x38/+0x3C | A/B material IDs (u32 expanded from shape+0x45) |
| +0x40/+0x44 | selected shape byte offsets relative to initial shape bases |

`0x61E6EC..76C` fills selected part offsets, selected material bytes, and transforms final witness points into *world-oriented* lever arms by subtracting the body's world translation. No rotation back into body space occurs. `0x630858` uses the normal to build a contact frame (`0x630530`) and independently transforms the two lever arms into that frame, so a single shared geometric centroid is not the general model. `0x631338` invokes the query; `0x63133C..37C` reject invalid records, depth not greater than 1e-5 (`0x547710`), and either ID equal to world+0x2C4 (excluded material). `0x631428` runs normal solver for mode 2; alternate mode calls callback without ordinary solve.

## 2. Primitive pair algorithms

Dispatcher at `0x61DCCC` uses combined shape-type key `(aType << 8) | bType`. `+0x46` flag bit 0 prevents collision on either shape; bit 1 prevents collision when a corresponding opposite-class condition is true (class boolean in query parameters). Caller constructs those booleans by comparing body state +0xD4 to 0x6E (`0x631278`, `0x631304`), but semantic enum names are unconfirmed.

| types | routine | analysis |
|---|---|---|
| 0,0 | 0x61DB18 → 0x61D8F8 | oriented box/box SAT |
| 0,1 | 0x61CEF0 | box/cylinder dedicated tests |
| 0,2 | 0x61A2B8 | box/sphere |
| 1,1 | 0x61BA90 → 0x61B7B4 | cylinder/cylinder |
| 1,2 | 0x619C90 | cylinder/sphere |
| 2,2 | 0x619A70 | sphere/sphere |
| other | 0xBF94B0 → 0x619450 → 0x618378 → 0x616878 → 0x614358 | generic path, algorithm not fully classified |

The reversed pairs invoke the same routines with swapped shapes and transforms; `0x61DF88..DFD4` then negates normal, swaps the response witness vectors, material IDs and shape offsets.

### Sphere–sphere

At `0x619A70..0x619C38`: load the transform translations and two radii (+0x50). Compute d = cA-cB and L = sqrt(dot(d,d)). Overlap = rA+rB-L. `0x619B14..B28` rejects depth <=0. If L > 1e-5 normalize d; otherwise use fallback vector (0,1,0,0) at `0x619A60`. Returned normal n points B to A, and the witness vectors are `pA=cA-rA*n`, `pB=cB+rB*n`. These exact operations establish positive overlap is penetration in the geometry path; the previous solver bias's sign is now verified for this primitive.

### Box–box

`0x61DB18` reads each box's transformed center and three axes, multiplies axes by the corresponding half extent, then calls `0x61D8F8`. This is a **true 3D separating-axis test**: test three A face axes, then three B face axes (same function with exchanged inputs), then nine edge-cross axes (nested 3x3 loops at `0x61D9C0..DA0C`). `0x61D758` computes axis projected support radii and signed center projection, rejects negative overlap and retains the smallest overlap seen; face branch chooses a supporting corner on the opposing box and returns the same world-space witness point for both bodies. This differs from an intersection polygon centroid. `0x61D408` computes cross-product axes (nearly parallel if norm² < ~1e-6 at `0x61D3E0`, then skip), normalizes and tests projected overlap. When winning edge axis selected, `0x61D100` computes clamped segment closest-point parameters and `0x61DA9C..DAE4` reconstructs separate witness points. This is verified structure/selection and not yet a numerical instruction-level port of every vector step.

### Cylinder primitives

`0x619C90` transforms sphere center into cylinder local frame, compares axial distance along local Y with cylinder axial extent, and radial length sqrt(x²+z²) with cylinder radius. Distinct branches handle cylinder endcap, cylindrical side, and outer edge (`0x619E30..0x61A20C`), establishing a flat-ended cylinder rather than merely a capsule. `0x61BA90` builds local Y-axis extent vectors and invokes `0x61B7B4` for two cylinders. The complete cylinder contact equations and generic solver are still outstanding.

## 3. Contacts against environment

A separate batch path `0x633138` initializes twenty 0x50-byte contact entries (not a permanent per-body twenty-point manifold), scans eligible object references and calls `0x632D50`. It filters body classes and skips some object categories, checks shape counts, and composes actual body/part transforms. Compound object queries first use `0x632780`, then detail shapes use `0x627500`. That routine independently dispatches shape types 0,1,2,3 to `0x627358,0x626F68,0x626798,0x625D28` respectively; flags bits 0/1 can reject environment collision. At `0x633024..0x6330CC` the valid shape/terrain result is copied into ordinary solver record:

- +0x00 = world hit point minus body translation;
- +0x20 = queried surface normal;
- +0x34 = query result +0x30 (penetration scalar);
- +0x38 = winning vehicle shape material byte at selected shape+0x45;
- +0x3C = scene query's material ID at query result+0x28;
- +0x40 = byte offset of selected vehicle shape relative to shape header+0x10;
- +0x44 = -1 (no second body collision part).

The solver is subsequently called at `0x633364` and `0x633430`.

## 4. Implementation boundaries and next evidence

A source-informed 3D pilot should use compound local collision shapes, 3D oriented-box SAT with support/edge witnesses, separate lever arms and the already recovered coupled impulse solver, not continue using projected 2D overlap centroid as if exact. Exact source numerical parity is *not yet proven* for the box witness code, cylinder cases, generic convex path, environment geometry source, or scheduling of multiple contacts.

The decoded executable proves how the material ID is retrieved from each shape, and how terrain material is passed from the scene query; the separate [vehicle archive audit](DRVSF-NATIVE-COLLISION-MATERIALS.md) now establishes the art-authored geometry and material assignments for all 150 supplied retail vehicles. City/world surface assignments and dynamic overrides still need verification. Do not substitute rendered GLB visual meshes and claim those are retail collision hulls. Data needed includes part record bytes, compound wrapper, local transforms, +0x44/+0x45/+0x46 and primitive dimensions. Distinguish friction for tire-ground forces from tire material on collision shape.


### Vehicle asset link and broadphase header confirmation

Vehicle initialization at `0x5AE174..0x5AE198` stores its asset header at vehicleClass+0x4C7C, and a descriptor array beginning assetHeader+0x60 at vehicleClass+0x4C80. First array count at assetHeader+0x10, stride 0x50. `0x5AE45C..0x5AE470` reads assetHeader byte +0x2B and first descriptor pointer +0x20, invokes `0x62380C` which returns resourceObject's pointer at +0x0C plus the index's low 24 bits; result is stored vehicleClass+0x4CC0. Initialization iterates the selected compound records using `0x63B040` (compound+0x10+offset) and `0x612ED8` (part+0x40 stride); each local translation is shifted by a shared vector, then `0x627CC0` recalculates the preliminary bounds. This proves the asset shape is separately identified and transformations may be adjusted as a part of vehicle setup.

`0x627EB0..0x627FB0` inserts a preliminary bounding box at wrapper+0x10, moves existing part bytes by 0x60, increments wrapper+0x04 length by 0x60 and +0x0C count by one, initializes orientation/transform from identity basis, type 0, material 0 and flags 0. Thus the preliminary shape behavior is directly verified. `0x627CC0..0x627E40` recomputes the preliminary box's local translation and half extents from all detailed children when count>1, and writes the bounding radius sqrt(sum(halfExtent²)) to wrapper+0x08.

A source-derived raw candidate scanner (`scan_compound.py`) tests wrapper length/count, all linked strides, plausible type/materials/extents and homogeneous orthonormal transforms. Its strict checks are for finding leads, not an authoritative asset parser; a valid encoded/compressed or unaligned asset can evade them.

### Box witness construction, refined

At `0x61D758`, a face axis u is oriented from the reference box toward the opposite box center (sign uses IEEE sign bit; ordinary +0 chooses +). Overlap is own half extent plus the other box's projected support radius minus absolute center projection. Negative overlap rejects. A candidate replaces the previous minimum if <= (thus later equal axis wins), unlike the compound pair maximum which uses strict >.

For a winning A face axis, let B's scaled half-axis vectors be hB0,hB1,hB2. The single shared world witness is:

`pA = pB = cB − ∑ sign(dot(u,hBj))*hBj`

Here sign(+0)=+1. The native function initializes the support at B.center then subtracts each signed half axis. It stores the same computed corner into both result vectors (0x61D8B0 and 0x61D8C0). B face axis uses the same algorithm with bodies reversed, choosing an A support corner; normal sign is adjusted by −1 for the A-axis phase and +1 for B-axis phase to maintain B→A output. This means centered face impacts do not intrinsically generate a centroid witness, and a recreation should not silently substitute one.

For winning cross axis `A.axis_i × B.axis_j` (`0x61D408`), normalize and orient working u toward B, construct A support edge at `cA+Σ_(k≠i)sign(dot(u,hAk))*hAk` and B support edge at `cB−Σ_(k≠j)sign(dot(u,hBk))*hBk`. Segment endpoints are each edge center ± its omitted half-axis vector. `0x61D100` solves clamped closest-segment parameters; `0x61DA94..0x61DAE4` interpolates each separate witness. Note source early-outs cross axes when running accumulated overlap already exceeds minimum; this avoids unnecessary support projection without changing the winner. As above, this high-level contact construction is instruction-read and not yet full numerical parity for every degenerate case.
