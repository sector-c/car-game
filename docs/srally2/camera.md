# Camera and road shape

Two things around the handling that decide how it feels: where the player looks from, and how much road there is to slide on. Addresses are hexadecimal program offsets of the arcade 20632-20635 program.

Each finding is marked **live** (checked in the game running in MAME 0.264) or **code** (read from the ROMs only).

## Two cameras

The view button switches between them (0x3F2E8). The driver's view is the one a race starts with. 0x2228 places both. (code)

| | Behind the car | Driver's view |
|---|---|---|
| Looks at or from | A point 0.6 m above the car's middle, about 1.23 m above the road | 0.75 m above the car's middle and 0.2 m ahead of it, about 1.38 m above the road |
| Distance | 5 m back and 0.5 m up, measured along the view | none |
| Direction | Follows the car's body slowly, see below | Turns, pitches and leans with the body |
| Angle of view | 84.4 degrees wide, 63.3 high, on a 4:3 screen | 67.5 wide, 50.6 high |

Each tick the camera behind does this:

```text
yaw   += (body yaw - yaw) / 16          # body yaw = direction of travel + visible slide
pitch  = car pitch / 2 - 5 degrees
```

- **It turns towards where the nose points, not where the car travels.** In a slide the player first sees the side of the car. Then the view swings in, and the road ahead runs off to one side.
- The delay works out at 15 ticks, a quarter of a second, in a steady turn.
- Switching views blends 10% per tick.

Logged over a Desert race with the view set to behind: 4.98 degrees down and 5.09 m back in the middle of the samples, and the yaw rule within 17 units of 65,536 per tick for half of them. In a hard slide the car appeared turned by about 27 degrees. (live)

## How wide and how tight the roads are

From the road points in the course ROMs, about 10 m apart. The Forest data did not match a path and is left out. (code)

| Course | Width: narrowest tenth / middle / widest tenth | Tighter than 40 m radius | Than 60 m | Than 100 m |
|---|---|---:|---:|---:|
| Mountain | 10.5 / 14.25 / 30 m | 2% | 8% | 28% |
| Desert | 7.5 / 11.5 / 15.5 m | | 0% | 6% |
| Riviera | 23.5 / 24.5 / 27.5 m | | 12% | |
| Swedish | 8 / 10 / 15 m | | 7% | |
| *Our Cedar Pass, at first* | 7.2 / 7.6 / 8.0 m | 9% | 23% | 40% |

A car that slides at up to 45 degrees needs the width of its own length. On 7.6 m there was hardly any room for that, so Cedar Pass is now 11.5 to 12.5 m wide. Its corners are as tight as before: three times as many tight ones as Mountain. That would take a new layout.

## In this repository

`godot/addons/slide_car/CarCamera.cs` and `web/js/camera.js` are both cameras with these numbers. They keep the height of the view, so a wide screen shows more to the sides than the arcade did. Split screens and upright phones use other angles.
