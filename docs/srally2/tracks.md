# How the tracks are built

Arcade 20632–20635 program. Addresses are hexadecimal program offsets, equal to RAM addresses at run time. **Live** means seen in the running game, **code** means read from the disassembly or data only.

Tracks are prebuilt data. Each course is cut into 256 slices along the road and several layers share the slice numbers.

| Course ID | Name | ROM bank | Driving polygons | Visible road polygons | Second version |
|---|---|---:|---:|---:|---:|
| 1 | Forest | 2 | 7,000 | 3,684 | same models |
| 2 | Mountain | 3 | 7,008 | 2,720 | same models |
| 3 | Desert | 3 | 6,902 | 2,659 | 2,659 |
| 4 | Riviera | 4 | 3,864 | 679 | same models |
| 5 | Swedish (Snowy) | 4 | 15,000 | 7,500 | 1,500 |

ID 0, DESERT_OLD, points at the Desert data. Bank k means offset k × 0x800000 in MAME's `:user1` region.

## Driving surface

The course record at 0xE8408 + ID × 0x60 holds a pointer at +0x54 to three words: slice count, slices and polygons. (code)

- **Slice**, 0x2C bytes: four XZ corners at +0x00, and at +0x28 a pointer to polygon indices ending in a negative value.
- **Polygon**, 0x130 bytes: centre XZ and squared radius, vertices from +0x10, vertex normals from +0x40, flags at +0x128. The low four flag bits are the [surface type](road-and-controls.md).
- 0xC014 answers each wheel query. 0xAB74 finds the slice, starting from the last known one. Only that slice's polygons are tested. The result is height, normal and flags.

On all four championship courses the player and every rival were inside the slice the game had recorded for them, in 488 samples per run of about 80 seconds each. (live)

## Visible road

0xDE1E0 + (ID + 1) × 12 holds the count and a pointer to 0x30-byte entries: XYZ of the model centre, then four pairs of display list address and size. Every model centre matches the average of the corners of the same numbered slice to 0.0001. 0x14AC0 builds one scene node per entry. 0x15010 puts the slice under each camera and its neighbour first in the drawing order, then adds the rest. (code)

### When the second version is used

**It depends on the number of linked players, not on distance.** 0x2D4D0 gives all four versions the same size limit, so the first one always wins and a slice that is too small on screen is skipped. With more than two linked players it sets the first limit to 1.0, which a road slice never reaches, and the second version takes over for the whole course.

| Linked cabinets | First limit | Second limit | Version |
|---:|---:|---:|---|
| none, 2 | 0.0014–0.0019 | same | first |
| 3, 4 | 1.0 | 0.0016–0.0019 | second |

The limits were read from the running game on Desert. (live) Which model the graphics chip then picks is inferred from them, because neither emulator used here applies these limits to the road.

On Swedish the second version has a fifth of the polygons. On Desert the shape is identical and only bit 17 of header word 6 differs, which Supermodel names the translucency pattern select. The other courses list the same model again. A flag at 0x22D5D4 also selects the second version. It is set from a Riviera position check at 0x3F7FC and has no effect on the road there.

The size limit scales with a draw distance value that changes along the road, such as 40 at the Desert start and 35 a few seconds later. (live)

## Scenery

Object lists are in the program at the addresses below, 0x18 bytes per object: type, slice, XYZ, heading and a parameter. Type 0xBB ends a list. Names come from 0xA0824. The lists were matched to courses by their positions. (code)

| Course | List | Objects |
|---|---|---:|
| Mountain | 0x100000 | 2,760 |
| Desert | 0x111940 | 1,067 |
| Riviera | 0x117D60 | 1,242 |
| Swedish | 0x11F1E8 | 1,475 |
| Riviera, course ID 6 | 0x127C48 | 291 |

Forest points at an empty list.

## Checks

`python3 probe_tracks.py /path/to/srally2.zip`, beside [verify_vehicle.py](verify_vehicle.py), prints the first table and checks the slice and model alignment. Light and fog are in [graphics.md](graphics.md).
