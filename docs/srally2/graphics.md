# Rally 2 graphics and vehicle assembly

Open [geometry.html](geometry.html) by downloading the raw file and opening it locally in a current browser with WebGL2 and DecompressionStream. Choose the original srally2.zip. No server, network requests or extraction step are needed. The viewer contains no ROM assets. It reads 28 chips: the four program chips, the sixteen graphics chips and eight banked chips that hold reflection shells and two of the texture sets.

It assembles each car with its livery, wheels, brakes, windows, crew, plates, exhaust, reflections and projected shadow. Each part has a switch. Steering, spin and suspension follow the traced wheel transform. Enter a decimal record ID to isolate any mesh, and choose a course texture set to see scenery with its textures. Texture memory shows both 2048 × 1024 pages as the board would hold them. Surface lighting is an approximation. The traced data drives everything else.

[verify_textures.py](verify_textures.py) repeats the texture directory check and prints the liveries, shells and reflection maps without a browser.

## Address conventions and validation

The [MAME Model 3 driver](https://github.com/mamedev/mame/blob/master/src/mame/sega/model3.cpp) documents the srally2 ROM lanes and interleave_vroms. Combining both permutations puts successive little-endian 16-bit samples from chips 20616 through 20631 in ascending chip order, one 32-byte group at a time. Program offsets below are bytes. VROM addresses count 32-bit words.

| Start | Exclusive end | Observed layout |
|---|---|---|
| 0x100000 | 0x3B6124 | Sequential scan suggests 5,553 polygon lists, 154,696 faces. Lower confidence than the indexed region. |
| 0x3C0000 | 0x715893 | 2,716 indexed lists, 201,301 faces |
| 0x720000 | 0x7F8064 | 108 texture packets, group 0 in the texture directory |

At program 0x145E4–0x145F0 the renderer indexes a directory at 0xA4BA8 with a 16-byte stride. Its first field is the polygon list address. Parsing the second region sequentially recovers **every one of the 2,716 starts**. The viewer checks that each end marker lands exactly on the next entry or the known final boundary.

The observed polygon layout is seven header words, followed by four words per newly supplied vertex. Word 0 bit 6 selects quad versus triangle. The low nibble selects previous face vertices in ascending slot order. Word 1 bit 2 ends the list after this face. The viewer takes the signed upper 24 bits of each XYZ word and divides by 2048. This scale aligns the bodies and wheel anchors. The low byte of each coordinate is a signed 8-bit vertex normal component, and the fourth word packs U in the upper half and V in the lower half. The indexed region contains 104,475 triangles and 96,826 quads.

## Eight vehicle records

At 0x14004–0x14020 the upper nibble of a car state word selects a 344-byte record at 0xEAA0C. Names below follow the separate table at 0xF23EC and are consistent with the silhouettes and with the car names painted on the liveries. IDs and polygon counts are decimal. A quad counts as one polygon.

| Slot | Label | Main ID | Main faces | Alternate faces | Indexed variants at +0x38, +0x3C, +0x44 | Wheel IDs, left and right | Window ID |
|---|---|---:|---:|---:|---|---|---:|
| 0 | Celica | 2469 | 1839 | 1043 | 1032 / 223 / 28 | 2507, 2508 | 2506 |
| 1 | Delta | 2477 | 1721 | 905 | 920 / 244 / 20 | 2536, 2537 | 2535 |
| 2 | Impreza | 2485 | 1752 | 892 | 892 / 338 / 25 | 2565, 2566 | 2564 |
| 3 | Stratos | 2498 | 1592 | 899 | 899 / 389 / 22 | 2682, 2683 | 2681 |
| 4 | Corolla | 2473 | 1796 | 1069 | 1069 / 437 / 21 | 2525, 2526 | 2516 |
| 5 | Escort | 2481 | 1815 | 1025 | 1025 / 452 / 31 | 2551, 2552 | 2543 |
| 6 | Lancer | 2489 | 1710 | 1012 | 1014 / 452 / 26 | 2581, 2582 | 2572 |
| 7 | Peugeot | 2495 | 1703 | 931 | 931 / 435 / 22 | 2667, 2668 | 2659 |

The primary body is drawn in menus and close views, and the alternate at +0x18 is the player car during a race. The indexed family at +0x38 is used for rivals. A size metric picks the level at 0x13B90: above 0.09 full detail, above 0.018 level 1, above 0.0054 level 2, above 0.0027 level 3, otherwise the car is not drawn. Tables at 0xEB514 and 0xEB524 also cap how many near rivals get each level. Slots +0x3C and +0x40 repeat the same ID for all eight cars.

Each record holds this set of parts. IDs are directory indexes. Entries marked address hold a VROM word address.

| Offset | Part |
|---|---|
| +0x00, +0x18 | Player body, primary and reduced |
| +0x14, +0x2C | Door plates for those bodies, drawn 1.002 wide to stay clear of the door |
| +0x1C, +0x20 | Left and right wheel, used on both axles |
| +0x24, +0x28 | Alternate wheel pair, chosen when the global at 0x2259F8 is 6 |
| +0x30, +0x34 | Exhaust, and a rough road kit with bull bar, snorkel, spare wheel and extra lamps |
| +0x38 to +0x44 | Rival bodies by level |
| +0x48 to +0x84 | Rival wheels by side and level, then the alternate set |
| +0x88, +0x8C, +0x90 | Rival plates, exhaust and rough road kit |
| +0x94 | Four wheel anchors |
| +0xC4 | Small trim drawn with the body (four cars), null record 2695 on the others |
| +0xC8, +0xCC, +0xD0, +0xD4 | Lit headlamps, lit rear lamps, second lamp set, kit lamps (addresses) |
| +0xD8, +0xDC | Driver name strips, extra trim |
| +0xE0 | Shadow model |
| +0xE4, +0xE8 | Window and body reflection strength, 0.7 and 0.9 |
| +0xEC to +0x133 | Lamp flare positions, drawn as billboards 2463 and 2464 |
| +0x134 | Windows and visible interior (address) |
| +0x138, +0x13C | Driver and co-driver (address of 2692), positions at +0x140 and +0x14C |

Earlier versions of this page gave each car four wheel IDs from +0x04 to +0x10, one per corner. They are really two left and right pairs, repeated at +0x1C to +0x28, and the normal pair serves both axles. The code also has per-car exceptions. The Lancer adds 2491, 2576 or 2621 to its three body types. The Escort adds an 18-face roof piece from program address 0x200004 or 0x202118. The Stratos replaces its windows with 0x20AA44. The lit rear lamps of the Celica and Delta come from 0x2005E0 and 0x201380.

A ninth detailed body at ID **2492** (0x659A32, 1,921 faces) uses the Lancer texture layout and closely resembles 2489 with a wider bounding box. No car record, pointer table or immediate load in the program refers to it. It is probably a leftover, but an indirect reference cannot be ruled out.

Model space is left-handed: X right, Y up, Z forward. The first viewer drew it right-handed, so the cars were mirrored. The liveries read correctly now.

## Textures

The texture directory at 0xA4AA8 has 32 pairs of count and pointer, directly before the model directory. Each entry is 12 bytes: source address, Real3D upload header and size. **All 977 references match** the size and header stored in the packet they point to. Addresses below 0x4000000 are VROM bytes. Addresses at 0xFF000000 are banked program ROM, bank 5, the upper halves of chips 20610–20613.

A packet is one word holding size + 8, the upload header, then the samples. The following packet starts 1 + firstWord / 8 words later. The rule of 1 + firstWord / 4 given here before skipped every second packet.

| Header bits | Meaning |
|---|---|
| 0–5, 7–11 | X and Y in 32-texel tiles |
| 14–16, 17–19 | Width and height as 32 << n |
| 20 | Page |
| 21–23 | Byte lanes and 16-bit flag, all set in this game |
| 24–31 | Upload type, always 0: image followed by mipmaps |

Samples are 16-bit in 8 × 8 blocks. Rows inside a block interleave as 0 1 4 5 8 9 12 13 / 2 3 6 7 10 11 14 15, and the two samples of each 32-bit word are swapped. Mipmap m goes to X = 2048 − (2048 >> m) + (x >> m) and Y = 1024 − (1024 >> m) + (y >> m).

| Groups | Contents |
|---|---|
| 0 | 110 packets for all cars: rival liveries, wheels, plates, menu reflection |
| 1–6, 9, 13, 14 | Course and scene sets |
| 15 | 284 small tiles whose destination is replaced at upload |
| 16–23 | Player liveries, six packets per car in slot order |

The six livery packets always land on page 0: two body sheets at (0, 0) and (0, 128), two more at (0, 256) and (256, 256), the interior sheet at (512, 0) and a wheel face at (512, 256). Only one player livery is resident at a time, which is why every car body uses the same texture coordinates. In a running race, that area of texture memory matched group 21 exactly for the Escort.

### Polygon material

| Header word | Fields |
|---|---|
| 0 | Bit 7 specular |
| 1 | Bit 6 full texel UV, otherwise 1/8 texel. Bit 4 double sided. Bits 8–31 normal X |
| 2, 3 | Bits 8–31 normal Y and Z. Word 2 bits 0 and 1 mirror V and U. Word 3 bits 0–2 and 3–5 height and width |
| 4, 5 | Color, page (word 4 bit 6), tile X (word 4 bits 0–4, word 5 bit 7) and tile Y (word 5 bits 0–4) |
| 6 | Bit 31 cut-out, bit 23 opaque, bits 18–22 alpha, bit 16 unlit, bit 10 textured, bits 7–9 format, bits 5–6 shininess |

Every textured face in the 2,716 records uses one of two formats: 0, five bits per color with a transparency bit, or 7, four bits each for red, green, blue and alpha.

Plates and driver names use a tile override in the scene node instead of separate models. Setting bit 15 of node word 2 moves the texture to tile X in bits 7–13 and tile Y in bits 0–6. The program keeps one header per entrant at 0x130F34 and 0x130F74 in RAM.

## Reflections

The shine on the cars is a second set of meshes, not a lighting effect. Directory entries 2716 to 2932 continue into banked program ROM, chips 20602–20605. There, a table at **0x12D848** gives each car four shells: body, side windows for outside views, side windows for the alternate view, and windscreen. Third directory field 1 marks a polygon list and 2 marks other data, which appears to be animation and is not decoded.

The stored shells have no texture coordinates. The routine at 0x22570 rewrites each one every frame as a sphere map. With vertex normal n and the first two rows of a rotation matrix:

    u = width  × (0.5 − 0.5 × scaleU × dot(n, row0) − offsetU)
    v = height × (0.5 + 0.5 × scaleV × dot(n, row1) − offsetV)

The faces become unlit, format 7 and translucent. A frame captured from a running race confirms this: a linear fit from normals to the generated coordinates leaves at most 0.6 of a 1/8 texel, which is rounding. The fitted rotation equals the car's world matrix in that frame.

- **In a race** the body shell uses the car's world rotation, so the scenery slides over the paint as the car turns. Strength is record +0xE8 divided by level + 1. Windows use the direction of the road at that point, and their V offset scrolls with distance travelled.
- **In menus** both use the view matrix and the map at header 0xE2BB44 in group 0.
- **Per course** a table at 0x12D8C8 with a 0x280-byte stride lists ranges as end position, window map, body map, V scale and scroll rate. The tree, fence or sky reflected in the windows therefore changes along the stage. Shells are drawn down to rival level 2.

## Shadow

The model at +0xE0 is black with alpha 23/32. It is drawn in a separate pass with a matrix that flattens it onto the ground along the light direction. In one captured frame each unit of height moved the shadow by −0.839 in X and −0.57 in Z, in car space. The viewer uses that direction for its light. Record 2693 is a flat blob for simpler cases.

## Wheels

The routine at 0x130D8 builds each wheel in this order. V is the vehicle structure described in the [physics notes](vehicle-physics.md).

1. Translate to anchor X, suspension height V[0x24 + 4i] plus V[0x78] (front) or V[0x7C] (rear), and anchor Z.
2. Front wheels only: rotate about Y by V[0x20].
3. At levels 0 and 1, draw the brake caliper, 2688 left or 2689 right, which does not spin.
4. Rotate about X by −V[0x54 + 4i] and draw the wheel. The brake disc, 2918 or 2919, uses the same matrix.

All four live matrices in a captured race frame matched this sequence. V[0x64 + 4i] adds the spin per frame. The visible spin was slower than the road speed would require, about 0.69 radians per frame at 137 km/h, presumably to avoid strobing.

The anchors at +0x94 match the wheelbase in the physics record, but the physics lateral offsets are wider, ±0.84 against ±0.74 on the Celica. The Stratos even uses different spacing front and rear. Keep visual anchors and physical contact points separate.

## Test scope

The viewer was run in Chromium with the supplied ZIP. All 8 cars with 5 body types each, with the optional parts off and on, and all 2,752 polygon records rendered without an error. The file picker, a damaged ZIP, dragging, zoom, steering, record entry and the drive animation were exercised through the page. Other browsers were not tested.

Wheel matrices, the reflection mapping, the plate override, the shadow and the resident livery were compared with memory captured from the game running in MAME 0.264. That run needed one branch at 0x79434 patched to get past the network board check. It covered the Desert course with the Escort and the attract mode.

## Open questions

- The course number behind groups 1–6. Set 4 is Desert, confirmed live. The others are numbered only.
- What selects the rough road kit. The code tests for value 1 at 0x143628 for the current course position.
- The meaning of the lamp state bits in the car state word. The assignment above follows part positions and colors.
- Dirt on the plates and paint. Captured texture memory held splattered copies of some plates.
- The Real3D light and specular response, and directory entries of type 2.
