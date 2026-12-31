# Rally 2 graphics and vehicle assembly

Open [geometry.html](geometry.html) by downloading the raw file and opening it locally in a current browser that supports DecompressionStream with deflate-raw. Choose the original srally2.zip. No server, network requests or extraction step are needed. Only the four program and sixteen graphics entries are read for decoding. The viewer contains no ROM assets.

Drag to rotate, choose an orthographic view, toggle the cabin and wheels, or enter a decimal record ID to isolate a mesh. Reassemble restores the selected car. The overlays use static coordinates for comparison across body variants. The renderer uses depth-sorted polygons, so intersecting faces can overlap incorrectly.

## Address conventions and validation

The [MAME Model 3 driver](https://github.com/mamedev/mame/blob/master/src/mame/sega/model3.cpp) documents the srally2 ROM lanes and interleave_vroms. Combining both permutations puts successive little-endian 16-bit samples from chips 20616 through 20631 in ascending chip order, one 32-byte group at a time. Program offsets below are bytes. VROM addresses count 32-bit words.

| Start | Exclusive end | Observed layout |
|---|---|---|
| 0x100000 | 0x3B6124 | Sequential scan suggests 5,553 polygon lists, 154,696 faces. Lower confidence than the indexed region. |
| 0x3C0000 | 0x715893 | 2,716 indexed lists, 201,301 faces |
| 0x720000 | 0x7F8064 | 54 candidate texture packets with a consistent length rule |

At program 0x145E4–0x145F0 the renderer indexes a directory at 0xA4BA8 with a 16-byte stride. Its first field is the polygon list address. Parsing the second region sequentially recovers **every one of the 2,716 starts**. The viewer checks that each end marker lands exactly on the next entry or the known final boundary.

The observed polygon layout is seven header words, followed by four words per newly supplied vertex. Word 0 bit 6 selects quad versus triangle. The low nibble selects previous face vertices in ascending slot order. Word 1 bit 2 ends the list after this face. The viewer takes the signed upper 24 bits of each XYZ word and divides by 2048. This scale aligns the bodies and wheel anchors. The fourth word, material flags and low coordinate bytes are left out of the visualization. The indexed region contains 104,475 triangles and 96,826 quads.

## Eight vehicle records

At 0x14004–0x14020 the upper nibble of a car state word selects a 344-byte record at 0xEAA0C. Names below follow the separate table at 0xF23EC and are consistent with the inspected silhouettes. IDs and polygon counts are decimal. A quad counts as one polygon.

| Slot | Label | Main ID | Main faces | Alternate faces | Indexed variants at +0x38, +0x3C, +0x44 | Wheel IDs | Cabin candidate ID |
|---|---|---:|---:|---:|---|---|---:|
| 0 | Celica | 2469 | 1839 | 1043 | 1032 / 223 / 28 | 2507–2510 | 2506 |
| 1 | Delta | 2477 | 1721 | 905 | 920 / 244 / 20 | 2536–2539 | 2535 |
| 2 | Impreza | 2485 | 1752 | 892 | 892 / 338 / 25 | 2565–2568 | 2564 |
| 3 | Stratos | 2498 | 1592 | 899 | 899 / 389 / 22 | 2682–2685 | 2681 |
| 4 | Corolla | 2473 | 1796 | 1069 | 1069 / 437 / 21 | 2525–2528 | 2516 |
| 5 | Escort | 2481 | 1815 | 1025 | 1025 / 452 / 31 | 2551–2554 | 2543 |
| 6 | Lancer | 2489 | 1710 | 1012 | 1014 / 452 / 26 | 2581–2584 | 2572 |
| 7 | Peugeot | 2495 | 1703 | 931 | 931 / 435 / 22 | 2667–2670 | 2659 |

The renderer reads the primary body at 0x13454, an alternate at 0x134CC, and an indexed family at 0x13544–0x1354C. Slots +0x3C and +0x40 repeat the same ID for all eight cars. The exact camera and distance thresholds are unresolved. The debug label at 0xF26BC refers to the course and is insufficient evidence for car thresholds.

A ninth detailed body at ID **2492** (0x659A32, 1,921 faces) closely resembles 2489 and has a wider bounding box. It is absent from the eight main slots. Its gameplay role is unknown.

## Celica example

The directory field at 0xAE5F8 points to 0x61F2CF. That body contains 902 triangles and 937 quads. The four 116-face wheel records and a 54-face cabin overlay bring the viewer assembly to 2,357 faces. This is a diagnostic combination, not a measured draw count.

The record stores four XYZ triples at +0x94, consumed by code including 0x1A9D8. For the Celica they have X = ±.74, Y = −.20 and Z = ±1.267. Its visual axle separation matches the [physics record](vehicle-physics.md), but the physics lateral offsets are ±.84. The Stratos graphics record even uses different lateral spacing front and rear. Visual anchors and physical contact points should be tracked separately.

At 0x13660 a rendering branch reads +0x134 directly as a VROM address. The Celica value 0x67AEA3 resolves to ID 2506. Its projected geometry fits the cabin and includes interior surfaces. The viewer uses opaque blue shading. Original transparency, reflection behavior and a special slot-3 branch at 0x1364C are unresolved.

## Texture lead and remaining work

At 0x720000 the first two words are 0x2AAAC and 0x00E4F058. Advancing by 1 + firstWord / 4 leads to 0x72AAAC and works for 54 consecutive candidates. This initial rule alone does not parse the entire remaining ROM. Trace the upload commands and page selection before assigning texture regions to car liveries. Shadows, environment mapping and moving wheel transforms also require additional tracing.

## Test scope

The exact viewer JavaScript was run on the supplied ZIP in Node with stubbed browser controls and canvas calls. All 40 car/variant combinations and manual ID 2492 were exercised. Independent projected plots verified the silhouettes and static attachment positions. The browser UI itself still needs an end-to-end run.
