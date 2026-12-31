# Rally 2 graphics and vehicle assembly

Open [geometry.html](geometry.html) by downloading the raw file and opening it locally in a current browser with WebGL2 and DecompressionStream. Choose the original srally2.zip. No server, network requests or extraction step are needed. The viewer contains no ROM assets. It reads 28 chips: the four program chips, the sixteen graphics chips and eight banked chips that hold reflection shells and two of the texture sets.

It assembles each car with its livery, wheels, brakes, windows, crew, plates, exhaust, reflections and projected shadow. Each part has a switch. Steering, spin and suspension follow the traced wheel transform. The people list plays every animation and shows how the cameramen react to a car. Enter a decimal record ID to isolate any mesh, and choose a course to load its scenery textures, light levels, reflections and rough-road kit. Texture memory shows both 2048 × 1024 pages as the board would hold them. The shape of the highlights is an approximation. The traced data drives everything else.

[verify_textures.py](verify_textures.py) repeats the texture directory check and prints the liveries, shells and reflection maps without a browser. [verify_animations.py](verify_animations.py) checks the animation table and counts the people on each course.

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
| +0xC8, +0xCC, +0xD0, +0xD4 | Headlamps, brake lamps, tail lamps, kit lamps (addresses) |
| +0xD8, +0xDC | Driver name strips, extra trim |
| +0xE0 | Shadow model |
| +0xE4, +0xE8 | Window and body reflection strength, 0.7 and 0.9 |
| +0xEC to +0x133 | Lamp flare positions, drawn as billboards 2463 and 2464 |
| +0x134 | Windows and visible interior (address) |
| +0x138, +0x13C | Driver and co-driver (address of 2692), positions at +0x140 and +0x14C |

Earlier versions of this page gave each car four wheel IDs from +0x04 to +0x10, one per corner. They are really two left and right pairs, repeated at +0x1C to +0x28, and the normal pair serves both axles. The code also has per-car exceptions. The Lancer adds 2491, 2576 or 2621 to its three body types. The Escort adds an 18-face roof piece from program address 0x200004 or 0x202118. The Stratos replaces its windows with 0x20AA44. The Celica and Delta take some [lamps](#lamps) from program ROM.

A ninth detailed body at ID **2492** (0x659A32, 1,921 faces) is a one-piece Lancer. It shares 2,323 of its 2,607 vertices with the player body 2489. The game's body leaves holes for the lamps and adds them as separate parts. 2492 has the head, fog and tail lamps, their lenses and the door mirrors built in, which makes it 8 cm wider if a unit is a meter. It lacks the windscreen banner and has plain window frames. No car record, pointer table or immediate load refers to it. It looks like the Lancer from before the lamps were split off so they could be switched on.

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
| 1–6 | Courses 1 to 6: DESERT_OLD, FOREST, MOUNTAIN, DESERT, RIVIERA, SWEDISH |
| 13 | People, animals and camera gear. Resident beside every course set |
| 9 | Selection menus: car and course pictures, transmission, game mode texts in Japanese and English, digits |
| 14 | Racing overalls and caps for each car's crew, see [below](#the-winners-scene) |
| 15 | 284 replacement tiles: dirty liveries, numbered plates and dirty plates |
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

The shine on the cars is a second set of meshes, not a lighting effect. Directory entries 2716 to 2932 continue into banked program ROM, chips 20602–20605. There, a table at **0x12D848** gives each car four shells: body, side windows for outside views, side windows for the alternate view, and windscreen. The second directory field is 1 for a plain polygon list and 2 for a [bendable mesh](#bendable-meshes).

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

The disc glows under braking. The routine at 0x1D5AC keeps a heat value from 0 to 1 per wheel. Each frame it adds spin × 0.1 while the brake flag is set and subtracts 0.005. The result picks one of 256 colors built at 0x1D7D8, with t = heat: red 40 + 215t², green 40 + 20t⁵, blue 40. The disc is textured, so textured faces must be multiplied by their polygon color. The viewer now does that for every face.

## Courses, light and the rough-road kit

The global at 0x2259F8 is the course number. The name table at 0xF27B8 reads DESERT_OLD, FOREST, MOUNTAIN, DESERT, RIVIERA, SWEDISH, INVALID(6), INVALID(7) for 1 to 8. The scenery in texture groups 1 to 6 fits those names. DESERT_OLD has only seven small packets, a strip of forest fence, and its course record now points at DESERT.

The practice menu maps its four slots to courses through the table at 0xF1F20, which holds 3, 2, 4, 5 counting from 0. Writing 1 over the Mountain slot (0xF1F24) starts a race on **FOREST**, which the game never offers. It ran for 80 emulated seconds in MAME with road, collision, scenery, a rival car, light and snow all working. It has no spectators, and the clock stayed at 99. With no steering the car crawled along the edge, so a full lap has not been driven. The [Gamoover](https://www.gamoover.net/Forums/index.php?topic=45981) forum reported this course first, on 15 November 2026. The loaded scene holds the whole 4.2 km loop as 256 road pieces and just over 300 scenery pieces in VROM. The snowflake picture is only in Swedish's texture group, so the snow on Forest shows bits of an unrelated texture instead. Writing 0 gives the normal Desert.

Course records start at 0xE8408 with a 0x60-byte stride. They hold the sun direction at +0x18, ambient light at +0x30 and sun strength at +0x34. A second table at 0x12FCC8, 0x240 bytes per course and 0x24 per row, adjusts them along the road:

| Row field | Meaning |
|---|---|
| +0x00 | Road position where the row starts, 999 at the end |
| +0x04 | Effect type |
| +0x08 | Effect strength |
| +0x0C, +0x10 | Multipliers for sun strength and ambient light |
| +0x14 to +0x1C | Fog color |
| +0x20 | Fog distance |

At load time the rows are blended along the road into one 0x20-byte record per slice at 0x143628. Each frame the routine at 0x1CEBC acts on the type of the current slice:

| Type | Courses | What it does |
|---|---|---|
| 0 | Mountain | Nothing extra |
| 1 | Desert, DESERT_OLD | Selects the rough-road kit. The strength is ignored |
| 2 | Forest, Swedish | Falling snow around the camera (0x246D8). The strength sets how much |
| 3 | None | Nothing extra |
| 4 | Riviera | Night: headlight beam, street lamps and brake lamp flares. The strength is 0 and ignored |

The number of flakes is 300 × strength, at most 300. They drift through an 8-unit box that moves with the camera, and flakes closer than one unit are skipped. The flake is record 2712. On Swedish the snow starts at 0, rises to full strength about a quarter of the way round, and fades out by the end of the lap, while the fog closes in from 350 to 90 units. Forest has one heavy patch halfway, with fog going from 3,000 to 90.

The captured Desert frame had sun 0.6 and ambient 0.695. The tables give 1.0 × 0.6 and 0.5 × 1.4, so they agree to within the 8-bit rounding of the ambient value. The same check holds on the others: ambient 0.45 on Mountain, 0.26 on Forest and 0.5 × 1.4 on Swedish, with fog density equal to 1 / distance and the fog color from the table. The player's own car is drawn in a separate view that uses the course's base sun and ambient without the row multipliers. Riviera's scenery has its own lamp direction and an ambient of 0.4, set by the night code.

## Lamps

Bits of the car state word at +0x50:

| Bit | Meaning |
|---|---|
| 0x00000001 | Car is dirty |
| 0x00800000, 0x01000000 | Draw window and body reflections |
| 0x02000000 | Brake lamps, set while the brake input is above its threshold |
| 0x04000000 | Headlamps and tail lamps |

With the headlamp bit set and no kit, the program draws the tail lamps (+0xD0) and headlamps (+0xC8). With the kit it draws only +0xD4. The Stratos swaps these sets on Riviera and Desert. The Celica and Delta use program ROM models instead: 0x200CB0 and 0x201A4C for tail lamps, 0x2005E0 and 0x201380 for brake lamps. On Riviera, brake lamps also get flares.

## Dirt

Dirt is a texture swap, all or nothing. It does not build up gradually. The table at 0x131324 has 0x150 bytes per car: six livery slots, six rival slots, then twelve rows of six replacement tiles from group 15. Rows 2–4 are the player's mud set, 5–7 the rivals' mud, 8–10 the player's snow and 11–13 the rivals' snow. Three levels exist in each set, but they point to the same tiles. The mud set is used on course 4, the snow set everywhere else. Plates have the same choice in a table at 0xEBFB8, 0x24 bytes per number.

- **Player, Desert:** clean until any wheel touches surface type 4. The wheel surfaces are the four nibbles at V+0x46.
- **Player, Swedish:** always dirty.
- **Player, other courses:** clean.
- **Rivals:** dirty from the start in game modes 3 and 5 of the global at 0x22CF44.

The captured Desert race had five dirty rival liveries and five dirty plates. Rebuilding all eight rival liveries and all eight plates from these tables matched texture memory exactly, except for about 1% of the Celica roof. The program patches that one tile from its own memory.

## Bendable meshes

The 181 type 2 entries between 2716 and 2932 are meshes that the processor bends itself. All values are big-endian words:

1. Vertex count N, then N vertices of seven words: flag, position X Y Z and normal X Y Z as floats.
2. Word count M, then M words of ordinary polygon list. The first word of each polygon vertex holds a vertex index in its upper 24 bits, and the fourth holds UV.
3. Group count, then for each group a vertex count, a weight as a float and the vertex indices.

Weights run from 0 to 1 in up to four steps. A vertex of weight w lies w of the way between where the first joint and the second joint would carry it:

    v' = v + w (R1⁻¹ R2 v − v), then the first joint's matrix

R1 and R2 are the rotations of the two joints. The routine at 0x35AA0 does this every frame, scales the result by 0.1 and writes a new polygon list to RAM. Every polygon list decodes with valid indices. The group table of 2791 is damaged, and eleven entries (2720, 2920–2922, 2924–2928, 2931, 2932) have no groups and are not bent by joints.

The animation table uses 101 of the 181. They are the detailed people: start marshals, press, TV crews and the car crews. The other 80 are:

| Records | What they are |
|---|---|
| 2920, 2924, 2926 | **Used.** Waving flags, moved by a cloth simulation: 2920 is the start marshal's checkered flag, 2926 flies twice in the winners' scene |
| 2927, 2931 | **Used.** Strips loaded by the tire effect code at 0x26CD8 (tread marks and wheel spin smoke) |
| 2921, 2922, 2925, 2928, 2932 | Spare flags and strips. No reference found |
| 2720 | Celica body for a **cut crash damage system**, see below |
| 2749–2757, 2767–2775, 2848–2883, 2893–2901 | Seven spare figures of nine meshes each. By vertex and group counts, 2875–2883 and 2893–2901 are twins of the two start marshals and the others match the car crews |
| 2788–2791, 2839, 2845 | Loose parts next to the press figures |

No reference to the spare figures has been found, so their role is inferred from their shape and position in the directory.

**Denting.** The routine at 0x20D40 copies body 2720 to RAM. The one at 0x209AC then pushes every vertex that lies beyond a set of planes back onto the plane and rebuilds the polygon list, so the body would crumple where something hit it. Neither has a caller, and only the Celica has such a body.

## Animations

The table at **0x8D2B8** holds 161 records of 0x1EC bytes:

| Offset | Meaning |
|---|---|
| +0 | Keyframe data, a banked address at 0xFF000000 |
| +4 | Frame count |
| +8 | Joint count in the low byte. 0x40000000 selects matrix keyframes. The meaning of 0x20000000 is unknown |
| +0xC | Up to 40 parts of three words: model, joint, second joint. A second joint of −1 means the part is rigid. Model 0 ends the list |

A frame stores every joint in order, relative to the object and not to a parent joint. Matrix joints take 12 floats: nine rotation values, then the position. The others take 20 bytes: three position floats, then X, Y and Z angles as signed 16-bit values where 0x10000 is a full turn. A point is turned about X, then Y, then Z, then moved. In all cases a part has a second joint exactly when its model is a type 2 mesh.

### Object names

The table at 0xA0824 has 187 rows of type, index, function and name. Types 0 and 1 are single models, 2 and 3 are animations, and 4 runs its own function. The names are Sega's: ZOU (elephant), KIRIN (giraffe), SIMAUMA (zebra), DACHO (ostrich), pressman_start, START_HAN, TV_ACT, CAMERAMAN1–12, CAMERAMAN_JUMP1–12.

Pointers at 0x12AB40 give each course its placement list. Entries are 24 bytes: type and slice as 16-bit values, position as three floats, heading and variant as 16-bit values, and a state word. Type 0xBB ends the list. Mountain has 2,760 entries, Desert 1,067, Riviera 1,242 and Swedish 1,475. The Forest pointer leads to an empty list.

### People who react to the car

| Course | Run | Jump | Cheer |
|---|---|---|---|
| Mountain | 18 | 4 | 889 |
| Desert | 32 | 0 | 289 |
| Riviera | 1 | 1 | 235 |
| Swedish | 21 | 3 | 307 |

**CAMERAMAN** (0x5EE24) gets out of the way. Its states are the functions 0x5E964, 0x5E7A0, 0x5E518 and 0x5E340:

1. Wait. Each frame the routine at 0x5E184 divides the distance to the player's car by the closing speed. Below 15 units it returns zero, and it returns infinity when the car is moving away. Rival cars are not tested.
2. When that time drops below the variant's limit of 60, 90 or 120 frames, play the startled animation.
3. Turn a quarter and run in a straight line at 0.116 or 0.139 units per frame, following the ground height. Variants that turn the other way play the run backwards, so they back off while facing the road.
4. Once there is no ground to stand on, keep going for about 20 frames and disappear. They return on the next lap.

The four variants are at 0xF58C0, 36 bytes each: animation rate, last startled frame, limit in frames, running speed, turn, camera flash switch and flash position. The still model, startled animation and run animation for each cameraman are listed from 0xF5950. Odd variant numbers mirror the person.

**CAMERAMAN_JUMP** (0x60640) uses the same test with a limit of 60 frames, then plays one jump and vanishes a second later. The ostrich also uses the test. The bird code calls it too, but was not traced further.

**MM_ spectators** (0x650F8) stand still as a single model until a crowd flag at 0x1D1FD0 is set, then loop a 29-frame cheer. In later stages the flag depends on race position. In the first it depends on a percentage at 0x22D610 passing 95, whose source is not settled.

All of these reacting people are built from rigid parts. The bending meshes belong to the larger figures seen in start, press and replay scenes.

## The winners' scene

The scene set up from 0x8630 uses Riviera's textures and plays animations 0xD and 0xE, a driver and co-driver with champagne. Before it starts, 0x1D978 dresses them for the player's car. The table at **0x131DA4** has seven rows of nine words: a packet of group 5, then one packet of group 14 for each car, or −1 to keep the original. The replacement is drawn over the group 5 tile. The viewer does the same for animations 9 to 15 with the selected car.

## Test scope

The viewer was run in Chromium with the supplied ZIP. All 8 cars with 5 body types each, with the optional parts off and on, and all 2,933 directory records rendered without an error. The file picker, a damaged ZIP, dragging, zoom, steering, record entry and the drive animation were exercised through the page. Other browsers were not tested.

Wheel matrices, the reflection mapping, the plate override, the shadow, light levels, dirt and the resident liveries were compared with memory captured from the game running in MAME 0.264. That run needed one branch at 0x79434 patched to get past the network board check. It covered the Desert course with the Escort and the attract mode.

Later runs covered Mountain, Riviera, Swedish and Forest, also with the Escort. On each, every packet of the course's own texture group and of group 13 was in texture memory, and light, ambient, fog color and fog density matched the tables. On the course menu all 58 packets of group 9 were loaded. Snow was tested by writing the strength in RAM: at 1.0 exactly 300 flakes were drawn. The winners' scene, the tire strips and the denting code come from reading the program and were not seen live.

The people list was tested the same way: all 149 entries at their first, middle and last frame, plus play, pause and the way back to a car.

Animation was checked against two moments of a Desert race. All 30 rigid parts of the start marshal matched the decoded joints, and so did every vertex of his nine bent meshes, within one step of the board's fixed-point format. Cameraman 2 was logged through a whole getaway. He reacted when the predicted time fell from 90.5 to 89.8 frames, turned by exactly 0x4000 and moved 0.139 units per frame. The jump, cheer and ostrich behavior comes from reading the code and was not seen live.

## Open questions

- The exact highlight curve. The ROM supplies a strength (word 0 bits 26–31) and a shininess level per polygon. The curve itself is inside the Real3D chip.
- Which scenes use the unnamed animations. The crew figure in animations 9 to 12 shows small gaps in the trousers in the viewer. The one in 13 to 15 does not.
- What the percentage at 0x22D610 measures.
- Whether anything in the program still selects FOREST without a patch.
