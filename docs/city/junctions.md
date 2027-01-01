# Openings off the road

A course feels like a place when the road you race on is not the only road there. Streets, ramps, car parks and driveways open off it in a city, and tracks, gates and lanes in the country. None of them need to be drivable: a few metres of road and a barrier are enough, as long as the scenery carries on behind it.

These numbers come from the user's copies of two console city courses: the drivable surface and cross-sections of one, and the lists of roadside pieces that another swaps in section by section, by day and at night. Only measurements and kinds of thing were taken. No model, texture, sign, layout or name from them is in this repository, and `levelkit` builds every opening from its own parameters.

## Where the road opens

Measured on 3.8 km of a street course, by comparing the whole drivable surface with the strip between its cross-sections.

| | Measured | What `levelkit` uses |
|---|---|---|
| Racing road, wall to wall | 17 to 20 m, two ways | the level's own `width` |
| Openings in 3.8 km | 16 | about one per 150 to 300 m |
| Gap between openings | median about 170 m, longest about 590 m | |
| Side streets: angle to the road | 55 to 90 degrees | `angle=90` |
| Side streets: width | 5 to 7 m one way, 11 to 12 m two ways | 7 m, 8 m at a crossroads |
| Side streets: drivable before closed | 8 to 30 m | `block=12` |
| Crossroads | both sides at the same place, about 12 m each | `crossroads` |
| Ramps: angle when they leave | 20 to 25 degrees | `angle=12` on a deck, less is gentler |
| Ramps: width | 8 to 9 m, about half the road | 7.5 m |
| Ramps: drivable before closed | 85 to 175 m | `block=60` |
| Ramps: gradient | 5 to 8%, up to 13 m of height | `rise`, at most 12% |
| Merges: angle they come in at | 15 to 50 degrees, from behind | `on_ramp`, `angle=168` |
| How often a ramp comes | every 600 to 1300 m | |

Openings come in clusters. Three side streets fell within 35 m of each other in one place, and pairs stood opposite each other as crossroads. Then 200 to 450 m went by with none. Behind every closed mouth the scenery went on: the street grid carried on well past where the car can go.

## What stands near a junction

The expressway course swaps in its own pieces near each branch. As kinds of thing, in our own words:

- Direction gantries and boards over the road before a fork, and arrow frames at the fork itself.
- Arrows for the ramp, painted and on boards.
- Attention and warning boards at the nose between two roads.
- Crash cushions at gore noses: rows of drums or water-filled tanks.
- Toll gates and their lanes where a ramp enters.
- Repair patches and tyre marks on the road near junctions.
- Lamps with a glow, more of them at junctions than along plain road.

The night set we had lists the lit boards, gantries and warning lights of the same sections, and speed cameras as well, and has no shadow list, since there is no sun. It is a more detailed version of the course than the day set, so the two don't show what night alone changes.

## What levelkit does with it

- `spurs` in a level file opens the road: side streets, crossroads, car parks, driveways and ramps in a city, and field gates, spectator lanes, track entrances and service paths in the country. See the [README](../../tools/levelkit/README.md#openings-off-the-road).
- The roadside gives way at the mouth. A square corner gets a rounded kerb, and a shallow one, as where a ramp leaves, gets a gore with hatching, a cushion of striped drums and a chevron board.
- The spur has its own surface, kerbs and pavements, parapets, or verges, and a barrier a little way in. Past it the road goes on for show, and in a city buildings line it and one closes its end.
- The barrier is real (concrete blocks, a gate arm, a site fence, cones, tape, a farm gate, straw bales or logs) or a wall of light that stops only the racers.
- Lamps light the corners of side streets, and the barriers carry amber warning lights that glow at night. The night build needs nothing else.
- `--check` floods the road and each spur on a fine grid and fails if a car could get past a barrier or out beside a mouth.
