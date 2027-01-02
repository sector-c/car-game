# Course editor

Draw a road from above, raise and lower it in 3D, and drive it straight away, before any scenery is built. It is a web page.

    npm install --prefix /tmp/npm three@0.186
    python3 build.py OUT --three /tmp/npm/node_modules/three
    python3 -m http.server -d OUT                                # then open http://localhost:8000

- **From above:** drag a point, or drag the road itself to bend it. "Draw road" takes a freehand line, and makes a circuit if it ends where it began. Colours show the speed of a computer driver.
- **3D heights:** drag a ball up or down. The strip at the bottom does the same.
- **Drive:** the car of the game on the plain road. F flags a spot, and the flag takes a note afterwards.
- **Side routes:** "Draw side route" takes a freehand line from a place on the road to another place on it. Drag its points and its two ends. "Way to drive" picks the main road or a side route, for the computer and for you, and barriers close the rest. A side route can only leave and join the main road, not cross it.
- **Roads that lead off:** side roads, field gates and crossroads, each closed a little way in. "Highway runs on" goes just before a bend: the highway runs straight on and the race turns off onto gravel or dirt. "Highway comes in" goes just after a bend and ends the loose stretch.
- **Crossings:** where the road crosses itself, the higher stretch gets a bridge or the lower one a tunnel, at the press of a button. A bridge needs 6 m between the two and a tunnel 7.5 m, at 30 degrees or more. The button under "To fix" lifts the upper road until it fits.
- **To fix** lists what the level builder would refuse.

Corner radius, banking, height, width and surface belong to points. Banking leans the road into its corner, full from end to end of it and level again 35 m away. Height runs evenly from point to point. Width and surface hold from halfway to the point before to halfway to the next.

## From a course to a level

1. Save the course as `tools/levelkit/sketches/NAME.json`. "Copy this course as text" gives the contents.
2. `python3 sketch.py start sketches/NAME.json --like cedar_pass` in `tools/levelkit` writes `levels/NAME.py`, which takes its road from the sketch.
3. The sketch brings its side routes as `branches` with one of the `layouts` each, and what leads off it as `spurs`. A highway needs a place with a region, so start with `--like anvil_valley`.
4. Dress the sides and build, as the [make-level skill](../../.claude/skills/make-level/SKILL.md) says.

When the page is an artifact that declares a database, "Save" keeps courses in its collection `courses`, one document each, with the whole course as JSON text in `course`. Elsewhere, copy and paste them.

| File | What it does |
|---|---|
| `js/course.js` | Turns points into the road, finds problems, and has the computer driver. It makes the same road as `levelkit/route.py` |
| `js/network.js` | Side routes, ways round, what leads off the road, and the ground the car stands on. It follows `Branch` and `Lap` in `route.py` and `highway` in `split.py` |
| `js/plan.js`, `js/view.js` | The map with the height strip, and the 3D view |
| `js/main.js` | Editing, driving, saving |
| `car.js`, `controls.js`, `sound.js` | Copied from [web](../../web/README.md) by `build.py` |

## Check it

    python3 tests/road.py                # the editor and the level builder make the same road of every level
    node tests/drive.mjs OUT             # the computer drives every course
    node tests/edit.mjs OUT SHOTS        # draws, bends, lifts, drives and saves in Chromium, with pictures. Add `phone` for a small screen

Change `route.py` together with `course.js` and `network.js`.
