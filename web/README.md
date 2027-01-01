# Cedar Pass in the browser

The race from `godot/demo/race_demo.tscn` as a web page, because Godot cannot export C# games to the browser. The driving, hits, rivals and race rules are ported from the C# files line by line. [three.js](https://threejs.org) draws it.

    npm install --prefix /tmp/npm three@0.186
    python3 build.py OUT --three /tmp/npm/node_modules/three     # needs godot/levels/cedar_pass and godot/cars, and pillow
    python3 -m http.server -d OUT                                # then open http://localhost:8000

| File | Ported from |
|---|---|
| `js/car.js` | `slide_car`: handling, suspension and hits between cars. Ground and wall lookups replace Godot's physics |
| `js/road.js` | The road part of `level_kit/Level.cs`, and `RacingLine.cs` |
| `js/drivers.js` | The two kinds of rival: `RivalDriver.cs` and `ArcadeDriver.cs` |
| `js/race.js` | `Race.cs`, and the rivals' paces from `RaceDemo.cs` |
| `js/view.js` | `Level.cs` and `CarVisual.cs`. Its light is matched to pictures of the Godot version |
| `js/controls.js`, `js/sound.js`, `js/main.js` | New: touch controls, made-up sounds, menu and screens |

When a number changes in the C# code, such as a rival's pace, change it here too. The car's tuning and the level come from the Godot folder when you build.

## Check it

    node tests/check.mjs OUT             # handling and hits against Godot's recordings, then seven races and 20 overtaking duels, in two seconds
    node tests/play.mjs OUT SHOTS        # plays the page in Chromium with the keyboard and saves pictures. Add `arcade` for the arcade rivals, and `phone` and `tall` for touch

Four automatic races finish within 0.6 s of the Godot version for every car, and most within 0.05 s.
