# Retail vehicle collider archive audit

This supplements the earlier [native constraint recovery](DRVSF-NATIVE-CONSTRAINTS.md). It answers the previously open question of whether the ordinary Car material actually appears on retail vehicle shapes. The owner supplied the PS3 vehicle archive; it was decoded locally (29,236 SDAT blocks; original SDAT SHA256 `d963482cb0c2e9a5ba26d59732864ba3841d346655485b9e1864f9bae3141a3a`; decoded SHA256 `e388bbbc22af58c57e522fdd1ced8bd54071f715a54e755fc8f2e51c16c63d43`). Original archive, meshes, tables, and private detailed geometry exports are **not** added to this repository.

## Asset format and verification

Outer CHNK directory entries are little endian, nested UPVH collision data is big endian. The authenticated executable's vehicle initialization at `0x5AE174–0x5AE2AC` agrees with the layout. 150 base vehicle UPVH chunks (150 distinct IDs) match the 150 IDs in the 450-entry VSCT table. Every collision wrapper, linked part and primitive stride was checked; maximum basis orthonormality error 4.7684e-7, positive finite dimensions throughout. There are 3,613 wrappers, 3,612 part references and 4,237 shape records (one unreferenced Car box).

- UPVH +0x10: u32 part descriptor count; descriptors at +0x60, stride 0x50. Descriptor +0x08/+0x0A: u16 category/code. +0x20: resource-relative u32 shape offset, FFFFFFFF absent; native resolver `0x62380C` masks high 8 bits. +0x1C/+0x1E signed link/transform indexes.
- UPVH +0x14: u32 vehicle ID. +0x18: collision section size at end of UPVH. Section starts with `(version=1, wrapperCount, payloadBytes, offset=16)` as four big endian u32. The header +0x0C is **not** a reliable collision wrapper count.
- Each wrapper: +0x00 serialized total length; +0x04 payload length; +0x08 bounding radius; +0x0C shape count. Each shape starts with 4×4 local transform, stride +0x40, type +0x44, material +0x45, flags +0x46, dimensions +0x50. Every archived shape in this fleet has stride 0x60. Box dimensions are half extents, cylinder dimensions are half height and radius.
- Primary compound category 4, first descriptor, runtime pointer at vehicleClass+0x4CC0. If it has >1 shape, first is a broad bound, not an actual contact surface. 110/150 vehicles use 1 bounding box + 4 detailed oriented boxes; five primary shapes have a single record (not a separate bound), remaining compounds vary. Do not use the bounding box as the actual collision hull.
- Wheel and other linked parts have separate local shapes and linked transforms. The 0xB0-byte transform table begins at UPVH+0x60+0x50*partCount+0x30*byte(+0x2A); translation column +0x30. Native setup reads transform link +0x1E and **negates** that translation before its further offset calculation, so raw archive coordinates are not automatically final world positions. All 624 relevant wheel records have valid links to this table.

Run the read-only audit:
```sh
python tools/drvsf/audit_collision_shapes.py /path/to/decoded/dngvehicles.sp
```
It uses no game assets unless supplied locally and emits aggregate counts. Optional --private-json is local research only.

## Material assignments, now verified

| Archived records | Count | Material |
|---|---:|---|
| Preliminary bounds in multi-shape wrappers | 151 | 0 Default (not a contact surface) |
| Detailed boxes | 3,444 | 9 Car |
| Detailed cylinders | 633 | 9 Car |
| Ramp Truck detailed boxes | 6 | 22 CarRough |
| Transport trailer detailed cylinders | 3 | 10 Tyre |
| Total | 4,237 | |

There are **4,086** detailed records, 4,077 tagged Car, i.e. 99.78% before runtime retagging. In the part descriptor mapping, category 1 body-part shapes contain 2,841 ordinary Car boxes and four Car cylinders, plus one CarRough box on Ramp Truck; category 4 primary shapes contain 602 Car boxes, eight Car cylinders and five CarRough boxes. Category 2 wheel shapes number 624; 621 archived as Car and three already Tyre. The lone unreferenced Car box accounts for the difference from the global counts.

This does not mean wheel collisions use Car at runtime. At `0x5ABF40–0x5AC0FC`, categories 2 and 7 with linked part (+0x1C != -1) go through wheel slot decoding; `0x5AC018` resolves the collision resource and +0x10 first shape, then calls `0x63A928` with literal **10** (stores u8 at shape+0x45). Thus the 624 qualifying category-2 cylinders' initial runtime tags are **Tyre**, not Car. The exact per-code slot mapping is 28→0, 30→1, 27→2, 29→3, 43→4, 42→5, 137→6, 138→7 (last two not present in supplied type-2 records). Body contacts use material Car; a wheel hit may use Tyre if the wheel is the selected collider. This material is separate from tire-ground traction coefficients.

### Exceptional retail vehicles

- **Ramp Truck**, ID 298, exact VSCT model key Ramp_Truck: primary category 4 code 11 has eight detailed boxes (three Car, five CarRough). Its additional descriptor category 1 code 61 is another CarRough box. The five main rough boxes geometrically follow the inclined ramp and platform; they are not arbitrary body friction values. This is the actual material for special ramp surfaces; callback recognizes material ID 22 separately.
- **Transport trailer**, ID 289, VSCT truncated key Trailer_Transpor: wheel codes 27, 29, 42 already authored as Tyre; remaining three cylinders are Car before the same wheel-retagging routine.
- None of the 150 UPVH sets author detailed shapes with Glass, Metal, CarPanel or CarDead material. Do not assign them just because a rendered part is glass or metal. Whether detached or destroyed items get a different runtime override outside this initialization remains open. The world/environment side reads its own collision-surface material ID; city collision assets were not in the supplied vehicle spool.

## Material pairs implications

The prior verified combination rules still hold for the ordinary path: multiply friction, multiply restitution, average tangent blend. Car–Car gives mu .1225, e .0001, blend .5. Car–Tyre gives .315, .008, .75; Tyre–Concrete gives .756, .44, 1; Car–CarRough gives .294, .0065, .75. These are **base combined values**, not a guarantee of the final impulse: the retail pre-solve callback changes parameters for special scenes and object classes (see separate special-branch evidence). Exact terrain/kerb tags need city geometry data or runtime observations.

## What to implement next

Use independent colliders fitted to our eleven original models, not copied licensed shape coordinates: conservative outer bound, distinct low-body/cabin/windscreen/rear OBBs, literal wheel cylinders, collision material byte-equivalent enum, part transform and flags. Keep full 3D center-of-mass/rotation and point velocity. Ordinary contacts must take the deepest eligible child pair, whereas within a box-pair SAT the minimum penetration axis wins. Retain separate world witnesses and pass the recovered contact equation the true 3D effective inverse-mass matrix. Implement wheel/cylinder and environment surface contacts in the same path and give special ramp geometry separate material. Test source parity and gameplay comparisons before retiring the planar pilot.
