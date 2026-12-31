# Opponents and linked play

How the arcade 20632–20635 program paces the computer cars, why first place is always reachable, and what changes when cabinets are linked. Addresses are hexadecimal program offsets, equal to RAM addresses at run time.

Each finding is marked **live** (seen in the game running in MAME 0.264) or **code** (read from the disassembly only). The cabinet link itself was never run.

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
- Two things can still disturb a rival: a collision pushes it sideways or forward, and within 19 road sections ahead of the player a rival directly behind a slower rival drops to 1 km/h below it (0x33380).
- Difficulty changes the time allowance table (0xE58C8 normal length, 0xE5B48 long). No use of it was found in the rival code. (code)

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

- **No computer cars.** 0x3FF38 takes a separate branch that enables only the other cabinets' cars. (code)
- **Catch-up boost for trailing players.** At 0x39F88 the game measures the gap to the leader in road sections, capped at 10. With `f = max(0.1, 1 - gap/10)`, top speed rises by `30 * (1 - f)` km/h, so 3 km/h per section up to 27. The speed lost through two impact terms (0x3A81C) is also multiplied by f. The leader gets nothing. (code, effect live)
- **The boost can be switched off.** 0x2C854 records whether each player is holding the brake more than halfway when the game mode is confirmed. At race start the host (0x3FC68) sets the flag shown as CORRECTION only if every player did. When set, 0x39F84 skips the boost. (code)
- **Shared clock.** The host owns the timer. A checkpoint reached by any linked player extends it for everyone (0x3EB38 and 0x3EDD0). (code)
- **Shared finish.** When any linked player's finish flag is up, each cabinet runs its own finish routine (0x3EC50). (code)
- **Host-ranked positions.** The host orders the cars and the others read their position from its data (0x2C4A4 and 0x2C530). (code)

To see the boost without a link, two branches (0x39F1C and 0x39F84) were replaced with no-ops so the handicap code ran against computer cars. In the Escort on Desert, with the gas held and the gap at its cap, effective top speed went from 266 to about 293 km/h. At the same frame the speedometer value was 199.8 instead of 180.7 km/h.

## Reproduction

`python3 probe_opponents.py /path/to/srally2.zip`, beside [verify_vehicle.py](verify_vehicle.py), prints the rival tables, player top speeds and position limits.

Open questions: the third value in the rival record, exact finish line positions, and behavior on real linked cabinets.
