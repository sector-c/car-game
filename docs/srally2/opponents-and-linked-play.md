# Opponents and linked play

How the arcade 20632–20635 program paces the computer cars, why first place is always reachable, and what changes when cabinets are linked. Addresses are hexadecimal program offsets, equal to RAM addresses at run time.

Each finding is marked **live** (seen in the running game) or **code** (read from the disassembly only). Computer cars were checked in MAME 0.264 and Supermodel r888, the cabinet link in Supermodel r888 with its simulated network board.

## Opponents run a fixed pace

Each rival has one 16-byte record at 0xEE140 + course × 0x100 + slot × 0x10: top speed in km/h, acceleration per tick, an unidentified value, and starting waypoint. The update at 0x3298C does this once per tick (60 per second):

```text
corner = clamp(0.0002 * distance(waypoint[i-5], waypoint[i+5])^2, 0.4, 1)
speed  = min(speed + accel, top * corner)
```

- Waypoints are about 10 m apart, so a corner factor below 1 only means the road bends.
- The formula has no player position, rank, clock or difficulty input. **There is no rubber-banding of computer cars.** (code)
- With the player parked and with the gas held, the five Desert rivals ran at the same 194, 180, 170, 160 and 150 km/h. (live)
- Rivals skip the standing start. They are created at 250 km/h and clamped to top speed on the first tick after GO. (live)
- All 16 rivals across the four championship courses reached exactly their table top speed and never exceeded top speed times the corner factor. (live)
- Two things can still disturb a rival: a collision pushes it sideways or forward while it is ahead of the player ([details](handling.md#hits-between-cars)), and within 19 road sections ahead of the player a rival directly behind a slower rival drops to 1 km/h below it (0x33380).
- Difficulty changes the time allowance table (0xE58C8 normal length, 0xE5B48 long). No use of it was found in the rival code. (code)

## How a rival steers

Rivals do not use the player's handling model. They move along the waypoints like a train, and only look like they drive. All of this section is **code**, from 0x3298C to 0x33CC0.

- **One line for everyone.** Each tick a rival finds its nearest waypoint `i`, looking up to 10 ahead. Its direction of travel turns 1/12 of the remaining angle towards waypoint `i+1`. Nothing moves it sideways except a hit, and nothing in the routine looks for a way around another car.
- **No braking before a bend.** Speed drops to the corner factor once the rival is there.
- **The slide is only drawn.** The body has its own direction. It turns 1/16 of the remaining angle per tick towards waypoint `i + 1 + trunc((corner - 0.4) * 7)`, so 1 to 5 waypoints ahead, and the car points into a bend early. The front wheels are drawn turned back by the difference.
- **Queueing** (0x33380): within 19 sections ahead of the player, a rival one section behind a slower one drops to 1 km/h below it.
- **Hits** only push a rival while it is within those 19 sections ahead of the player.
- A rival more than 100 m from its nearest waypoint is switched off.

[ArcadeDriver.cs](../../godot/addons/racing/ArcadeDriver.cs) is a Godot driver with these rules.

## First place is not on the road until the last stage

A championship starts at position 16 of 16. At each stage 0x3FF38 places at most this many rivals ahead:

```text
ahead = min(position - floor[stage], 6, course limit)      # position counts from 0
```

The floors at 0xF1908 are 10, 4, 2, 0. The course limit is at +0x70 of the round record (0xE8714, stride 0x7C). Position is then a base plus the number of cars ahead. Cars further up the order do not exist during that stage.

| Stage | Course | Best possible finish | Latest starting position that can still win overall |
|---|---|---:|---:|
| 1 | Desert | 11 | 16 |
| 2 | Mountain | 6 | 12 |
| 3 | Snowy | 4 | 7 |
| 4 | Riviera | 1 | 5 |

A perfect run is 16, 11, 6, 4, 1. The number of cars and base position matched for all four stages when started at positions 16, 13, 8 and 6. Stages 2 to 4 were reached by writing the stage and position into RAM. (live)

## The margin

Player top speed is a per-car, per-course value at 0xEFBA0 + car × 0x204 + course × 4. Finish times below replay the rival formula along the ROM waypoints, without collisions. The average is what the player needs over the same distance from a standing start. Both are estimates, since the finish line was assumed to be at the end of the waypoint loop.

| Course | Laps | Lead rival top speed | Head start | Rival finish | Average needed | Player top speed |
|---|---:|---:|---:|---:|---:|---:|
| Desert | 1 | 194 | 310 m | 60.0 s | 211 | 265–275 |
| Mountain | 1 | 190 | 200 m | 66.0 s | 186 | 255–260 |
| Snowy | 1 | 194 | 150 m | 60.1 s | 187 | 256–265 |
| Riviera | 2 | 200 | 230 m | 71.8 s | 164 | 256–258 |

## What changes in a linked race

Two, three and four cabinets were linked and raced on Desert. All of this section is **live** unless marked.

- **No computer cars.** Only the other cabinets' cars are on the road (0x3FF38).
- **Three laps by default** on Desert, instead of one.
- **Catch-up boost for trailing players.** At 0x39F88 the game measures the gap to the leader in road slices, capped at 10. With `f = max(0.1, 1 - gap/10)`, top speed rises by `30 * (1 - f)` km/h, so 3 km/h per slice up to 27. With the gap at its cap, the trailing Escort's top speed read 290.5 km/h against 263.7 with the boost off. The leader gets nothing. The speed lost through two impact terms (0x3A81C) is also multiplied by f. (last point: code)
- **The boost can be switched off with the brake.** Every player has to hold the brake more than halfway at the moment the final menu choice locks in and the race loads (0x2C854 and 0x2C978). With both players braking the boost was gone. With only one braking it stayed. Holding the brake earlier in the menus kept a confirmation from registering, so press it just before the last screen closes.
- **Shared clock.** A checkpoint reached by the leader gave the extra time to a car 77 slices behind within a few frames (0x3EB38 and 0x3EDD0).
- **Shared finish.** The race ended for both cabinets when the leader finished, with the other car still on slice 77 of 256 (0x3EC50).
- **Host-ranked positions.** The host orders the cars and the others read their position from its data (0x2C4A4 and 0x2C530). (code)
- **Simpler road with three or four players.** See [tracks.md](tracks.md).

For the finish test the lap count was set to 1 and the timer was held in RAM. The autopilot steering is a test script and not part of the game. The network board in Supermodel is a simulation, so real cabinet timing could differ.

## Reproduction

`python3 probe_opponents.py /path/to/srally2.zip`, beside [verify_vehicle.py](verify_vehicle.py), prints the rival tables, player top speeds and position limits.

Open questions: the third value in the rival record and exact finish line positions.
