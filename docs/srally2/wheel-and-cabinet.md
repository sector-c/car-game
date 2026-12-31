# Wheel force and moving cabinet

How the arcade 20632–20635 program drives the steering motor and the moving cabinet. Addresses are hexadecimal program offsets, equal to RAM addresses at run time.

Each finding is marked **live** (checked in the game running in MAME 0.264) or **code** (read from the ROMs only). No real cabinet was available.

## Path of the wheel force

1. The race program works out a force from −1 to 1 each frame at 0x3B694 and stores it at 0x224490.
2. 0x78DE4 applies the operator's strength setting and packs the force into one byte.
3. The byte goes to the drive board through 0xFE040010.
4. The drive board (Z80, epr-20512) looks the byte up in a table and sets the motor torque.

The game sends nothing but a force. All feel is calculated in the race program, and the drive board adds no spring of its own during a race.

## The force formula

```text
spring = sign(steer) * int((1 - drift) * grip * min(96 * |steer|, 32))
damper = sign(change) * min(1000 * |change|, 63)      # steering change since last frame
if the change is against the drift: damper *= 1 - drift
force  = (spring + damper) * surface_gain + rumble + shake
force  = clamp(force, -63, 63) / 63
```

| Input | Meaning | Address |
|---|---|---|
| steer | Steering, −1 to 1 | 0x1B0C60 |
| change | Difference of the raw steering value from last frame | 0x1B0C64 |
| drift | Drift angle divided by the car's limit, 0 to 1 | 0x13545C |
| grip | Ratio of two forces from the handling code, 1 when undefined | 0x1B0C5C |
| rumble | Sine wave, up to 8, from acceleration (speed gained since last frame). Halved unless a flag is set | 0x1B0C28 |
| shake | Random, up to 20, from suspension movement × the surface shake gain | 0x1B0C3C |

- The spring reaches full strength at a third of full lock, then stays flat. It is at most half of the total range.
- **The wheel goes light as the car drifts.** At the drift limit the spring is zero. This is the main cue for the player.
- Quick steering meets strong resistance. A change of 0.063 in one frame already uses the whole range.
- The force is zero in replays. (code)

The formula was compared with 651 updates from a Desert race with the wheel moved left and right on tarmac and loose ground. Rumble and shake are partly random, so they were treated as limits. Every update fell inside them. (live)

### Surface gains

| Surface code | Force gain | Shake gain | Cabinet pulse |
|---|---:|---:|---:|
| 0 (tarmac) | 1.0 | 500 | 6 |
| 1 (tarmac) | 0.9 | 500 | 6 |
| 2, 3 (loose) | 0.7 | 10000 | 4 |
| 4, 5 (water) | 0.8 | 80 | 2 |
| 6, 7 (loose) | 0.6 | 12000 | 2 |
| 8, 9 | 1.0 | 400 | 6 |
| 10 (snow) | 0.3 | 2000 | 4 |
| 11 (snow) | 0.5 | 2000 | 4 |
| 12 (loose) | 0.8 | 3000 | 3 |
| 13 (loose) | 0.7 | 3000 | 3 |

The tables are at 0x135504, 0x1354CC and 0x13548C. Codes are named from the sounds the game plays on them. The front surface is used while drifting to one side and the rear surface otherwise (0x3B7B0).

## Strength setting and the byte

```text
strength = setting * 0.0633                     # operator setting 0 to 15
value = force * (1 - (1 - strength) * |sin(force * 90 deg)|) * 128
```

Half of the value (0–63) is sent, with the spare half step alternated between frames. When the force changes direction, one zero is sent first. With the default setting of 10, all 843 logged frames fit this rule, allowing for one frame of delay. (live)

The setting does not simply scale the force. Low settings leave small forces alone and cut large ones, so at setting 0 a full force gives no torque at all. Torque out of 63:

| Force | Setting 0 | 5 | 10 | 15 |
|---:|---:|---:|---:|---:|
| 0.10 | 5 | 5 | 6 | 6 |
| 0.25 | 9 | 11 | 13 | 15 |
| 0.50 | 9 | 16 | 23 | 30 |
| 0.75 | 3 | 17 | 31 | 45 |
| 1.00 | 0 | 20 | 40 | 60 |

## Drive board commands

| Byte | Effect |
|---|---|
| 00–3F | Torque 80 + n, one direction |
| 40–7F | Torque 80 − n, the other direction |
| C1 | The drive board centers the wheel itself, used outside races |
| C7 | Race mode, motor idle until a force byte arrives |
| CB | Restart the wheel and cabinet self test |
| D0–DF | Choose which value the board reports back |
| F0–FF | Echo test |

The two force tables at 0x2A62 and 0x2AA2 are straight lines, so the board adds no curve. A byte must be read unchanged several times before it is accepted, which filters out glitches. (code)

## Moving cabinet

**The game does not send the cabinet a position or an angle.** It only switches three things, stored in the top bits of 0x22441C: (code)

| Bit | Output | Use |
|---|---|---|
| 80000000 | Motor | On for the whole race |
| 40000000 | Lock | On outside races, holds the cabinet still |
| 20000000 | Clutch | Connects and releases many times a second |

The motor runs all the time, and movement comes from the clutch pattern. Before the start it is on for one frame in four. (live) During a race it is on when any of these is true (0x3B0A0–0x3B248):

- the car is standing still
- a gear change happened in the last 5 updates
- the car has just landed, for as long as it was in the air
- speed fell by more than 0.2 m/s in one update, so very hard braking or a crash (0x1B0C28)
- otherwise by chance, about one update in N, where N is the cabinet pulse column above.

In the logged race the clutch was on in every one of the 80 updates with a gear change, sudden slowdown or stop. Otherwise it was on 19% of the time on tarmac code 0, 16% on code 2 and 49% on code 6, against 17%, 25% and 50% expected. Code 2 had only 51 updates. (live)

0x78218 adds safety rules before the outputs change. Motor start and lock each wait 30 frames, and motor and lock are never on together. The bits reach the hardware through 0xFE040014, and only if the operator setting COCKPIT REACTION is on. The cabinet's own position sensor is read into 0x224420, but nothing found in the race code uses it.

## For a new game

- A capped centering spring, a damper and a surface gain already give most of the feel.
- Multiply the spring by one minus drift, so the wheel lightens as the car lets go.
- Add small random shake from suspension speed, much stronger on gravel than on tarmac.
- The same inputs suit gamepad vibration: shake for the surface, short pulses for gear changes and landings.

## Reproduction

`python3 probe_feedback.py /path/to/srally2.zip`, beside [verify_vehicle.py](verify_vehicle.py), checks the drive board tables and prints the strength and surface tables.

Open questions: motor torque in physical units, which way each clutch pulse moves a real cabinet, and what the grip ratio measures in physical terms.
