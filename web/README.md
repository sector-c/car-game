# The game in the browser

Two pages on Cedar Pass: the race, and the [time rally](../godot/addons/time_rally/README.md) for one or two players.

They are `godot/demo/race_demo.tscn` and `time_rally_demo.tscn` as web pages, because Godot cannot export C# games to the browser. The driving, hits, rivals and race rules are ported from the C# files line by line. [three.js](https://threejs.org) draws it.

    npm install --prefix /tmp/npm three@0.186
    python3 build.py OUT --three /tmp/npm/node_modules/three     # needs godot/levels/cedar_pass and godot/cars, and pillow
    python3 build.py OUT2 --three /tmp/npm/node_modules/three --rally     # the time rally, needs ffmpeg as well
    python3 -m http.server -d OUT                                # then open http://localhost:8000

| File | Ported from |
|---|---|
| `js/car.js` | `slide_car`: handling, suspension and hits between cars. Ground and wall lookups replace Godot's physics |
| `js/camera.js`, `js/rumble.js` | `CarCamera.cs`, and the gamepad's shaking from `PlayerDriver.cs` |
| `js/road.js` | The road part of `level_kit/Level.cs`, and `RacingLine.cs` |
| `js/drivers.js` | The two kinds of rival: `RivalDriver.cs` and `ArcadeDriver.cs` |
| `js/race.js` | `Race.cs`, and the rivals' paces from `RaceDemo.cs` |
| `js/view.js` | `Level.cs` and `CarVisual.cs`. Its light is matched to pictures of the Godot version |
| `js/controls.js`, `js/sound.js`, `js/main.js` | New: touch controls, sounds made by the arcade's rules for pitch and loudness, menu and screens |
| `js/rally.js`, `js/course.js`, `js/announcer.js` | `time_rally`: the rules and the other cars, the ramps and signs, the voice |
| `rally.html`, `rally.css`, `js/rally-main.js` | New: the time rally's page, with split screen and a mirror |

Both pages share `car.js`, `race.js`, `view.js`, `controls.js` and `sound.js`, so run the checks of both after changing one.

When a number changes in the C# code, such as a rival's pace, change it here too. The car's tuning and the level come from the Godot folder when you build.

## Check it

    node tests/check.mjs OUT             # handling and hits against Godot's recordings, then seven races and 20 overtaking duels, in two seconds
    node tests/play.mjs OUT SHOTS        # plays the page in Chromium with the keyboard and saves pictures. Add `arcade` for the arcade rivals, and `phone` and `tall` for touch
    node tests/rally.mjs OUT2            # whole drives of the time rally, also with players who do odd things in front of a fast car. Add `trace` to see everything that happens
    node tests/rally-play.mjs OUT2 SHOTS # plays it with the keyboard. Add `two` for both players, or `phone` and `tall`

An automatic Medium race finishes within 0.05 s of the Godot version for the player's car and arcade rivals, and within 1.3 s for racing rivals, whose fights for the road go a little differently.
