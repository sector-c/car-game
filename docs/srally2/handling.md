# How the cars handle

The physics that Sega Rally 2 arcade (program 20632–20635) runs for the player's car in a race. Addresses are hexadecimal program offsets, equal to RAM addresses at run time.

**This replaces the handling parts of the older notes.** [vehicle-physics](vehicle-physics.md), [wheel-contact](wheel-contact.md), [body-integration](body-integration.md), [road-and-controls](road-and-controls.md) and [engine-and-brakes](engine-and-brakes.md) describe a separate model at 0x54000–0x5B000 that belongs to a leftover tuning menu. No reference to its start routine (0x55574) was found, and a race still ran normally with endless loops placed at its entry points 0x55574, 0x555CC and 0x550DC. The spring, grip, gear ratio, brake and surface numbers in those files do not apply to a race.

## The idea

The game does not simulate tires. The car has a speed, a direction of travel and a **slide angle**. Speed never depends on tire grip, and the slide angle is a value that steering and braking push up and that drains away by itself. Everything runs 60 times a second in 0x39AC8, called from 0x2FBFC.

```text
position += direction(heading) * speed / 60 + wall push + car push
car drawn at heading + visible slide
```

[handling_model.py](handling_model.py) is the whole planar model in runnable form. It is the exact reference. The formulas below are the same thing in short.

Units: angles are 65536 to a turn, so 182 is one degree. `v` is speed divided by the car's top speed for that course. Steering `st` is −1 to 1 and reaches full lock 80 counts either side of center. `gas` and `brake` are 0 to 1.

## Turning

```text
power  = smoothed gas (moves 20% of the way per tick in 1st, 10% in 2nd, 3% in 3rd, 1% in 4th)
grip   = steer * turn[front surface]
turn   = grip * (0.55 * (1 - power) + 1.05 * (1 - v) + 0.25)
       + 0.315 * visible_slide * slide_turn[rear surface]
       + handbrake term
heading += turn
```

- Lifting off makes the car turn harder. In 4th the effect builds slowly, because `power` lags. Braking speeds up that lag.
- The car turns less as it goes faster, but there is no understeer from overloaded front tires.
- A slide adds turning on its own, with the wheel straight. Full slide on tarmac adds about 34 degrees per second in the Escort.
- The steering filter slows as the slide grows. At the maximum slide it stops, so countersteering acts through the slide angle.
- A separate cap, `turn_limit * (1 - v) / (turn * v * gas)`, limits turning near top speed. Turning lost to that cap costs speed.

Escort turn rate at full lock with no slide, in degrees per second, full gas then off the gas:

| Surface | 60 km/h | 120 | 180 | 240 |
|---|---|---|---|---|
| Tarmac | 60 / 90 | 46 / 77 | 33 / 64 | 20 / 51 |
| Wet | 42 / 64 | 33 / 54 | 23 / 45 | 14 / 36 |
| Snow | 35 / 53 | 27 / 45 | 19 / 38 | 12 / 30 |
| Gravel | 28 / 43 | 22 / 36 | 16 / 30 | 9 / 24 |
| Dirt | 21 / 32 | 16 / 27 | 12 / 23 | 7 / 18 |
| Water | 14 / 21 | 11 / 18 | 8 / 15 | 5 / 12 |

## Sliding

```text
slide += 0.9 * slide_steer[rear surface] * st * |st|      only in gear
slide += slide_brake * st * |st| * brake
slide moves toward 0 by 50 * (1 - hold[rear surface] * power)
slide is limited to 45 degrees (Stratos 56, Peugeot 30)
visible_slide moves 11% of the way to slide each tick
```

- Steering input is squared, so small corrections barely start a slide.
- The recovery rate does not depend on speed, except for a cap that matters near top speed.
- `hold` is the main difference between surfaces. It is 0.30 on tarmac and 0.94 to 0.96 on gravel, dirt and snow. On loose ground with the gas held, a big slide hardly recovers. Lifting off or countersteering ends it.
- Small slides always recover at the full 50. The threshold is `slide_floor` times 10. On gravel it is 11 to 14 degrees for most cars, and 3 for the Delta and Corolla.
- Below 45% of top speed a small part of the slide turns into heading each tick.

Time for a full slide to straighten at 120 km/h in the Escort:

| | Tarmac | Gravel |
|---|---:|---:|
| Gas held, wheel straight | 3.3 s | still 35 degrees after 10 s |
| Off the gas, wheel straight | 2.0 s | 2.1 s |
| Gas held, full countersteer | 0.7 s | 0.4 s |

## Handbrake

It does not lock the rear wheels. It adds a turn of `steer * 100 * (1 - v)`, reduced again by `(1 - power)` on every car except the Peugeot, and costs 0.1 m/s per tick. It works only while steering the same way as the current slide. With the gas held it does little in the other seven cars.

## Speed, gears and brakes

```text
each tick:  speed -= losses
road_rpm    = 9000 * speed / (gear share * top speed)
wanted_rpm  = 500 + 8000 * gas
rpm         = road_rpm + (wanted_rpm - road_rpm) / inertia[gear]
speed moves halfway to the speed that matches rpm
```

There is no torque curve. Acceleration comes from `inertia`: 32, 48, 75 and 250 for gears 1 to 4 when speeding up in most cars. Gears reach about 50%, 65%, 86% and 100% of top speed. The automatic shifts up at 78% of that. Full gas asks for only 8500 of 9000 RPM, so real top speed is about 5% under the table value.

| Loss | Meters per second, per tick |
|---|---|
| Brake pedal, automatic | 0.561 |
| Brake pedal, manual | 0.33 |
| Handbrake | 0.1 |
| Steering at full lock | 0.001 |
| Slide at 45 degrees | 0.016 |
| Wall contact | 1.5 × push |
| Car contact | 0.2 × push |
| Wheelspin | up to 0.09 |
| Water | 0.025 |
| Dirt | 0.003 to 0.004 |

- **The automatic has 70% stronger brakes.** From 200 km/h it stops in 1.4 s, against 2.6 s for a manual car held in 4th.
- **Holding full gas on the start line is slower.** Leftover revs become wheelspin that costs speed for the first seconds. 0–100 takes 2.3 s instead of 1.7 s in the Escort.
- Hills have no effect on speed.

## Cars

Each car is 129 values at 0xEFBA0 + slot × 0x204, copied to 0x1B09D8 at the start of a race. Names use the order at 0xF23EC. Only slot 5, the Escort, was seen in a race.

| Slot | Car | Drive | Turn, tarmac / gravel | Build slide, tarmac / gravel | Recovery | Max slide | 0–100 | 0–200 |
|---|---|---|---|---|---:|---:|---:|---:|
| 0 | Celica | 4WD | 170 / 81 | 160 / 280 | 50 | 45° | 1.55 s | 8.2 s |
| 1 | Delta | 4WD | 170 / 80 | 190 / 410 | 50 | 45° | 1.70 s | 8.0 s |
| 2 | Impreza | 4WD | 170 / 81 | 160 / 280 | 50 | 45° | 1.55 s | 8.2 s |
| 3 | Stratos | rear | 180 / 100 | 150 / 300 | 33 | 56° | 1.67 s | 7.8 s |
| 4 | Corolla | 4WD | 170 / 80 | 190 / 410 | 50 | 45° | 1.70 s | 8.0 s |
| 5 | Escort | 4WD | 170 / 80 | 180 / 380 | 50 | 45° | 1.68 s | 8.0 s |
| 6 | Lancer | 4WD | 170 / 80 | 160 / 280 | 51 | 45° | 1.70 s | 8.1 s |
| 7 | Peugeot | front | 200 / 90 | 50 / 100 | 50 | 30° | 1.57 s | 7.0 s |

"Drive" is a reading of two flag bits at +0x20. They are 3 for the 4WD cars, 1 for the Stratos and 2 for the Peugeot. In the traced code they only affect the handbrake and the feedback strength. Acceleration times start from idle revs on tarmac and are model results.

Top speed is set per course as well as per car (+0x00, in km/h). The list is in [opponents](opponents-and-linked-play.md).

## Surfaces

Each wheel reads a surface number from the track. Only two wheels count: the front and rear wheels on the outside of the slide. So two wheels off the road either count fully or not at all, depending on which way the car is sliding. With no slide, the right wheels count.

The names come from the leftover tuning menu, which lists the same numbers. Escort values:

| Number | Surface | Turn | Build slide | Hold | Extra loss |
|---|---|---:|---:|---:|---:|
| 0, 1 | Tarmac | 170 | 180, 200 | .30 | 0 |
| 2, 3 | Gravel | 80 | 380 | .94 | .00002, .00003 |
| 4, 5 | Water | 40 | 0 | .94 | .025 |
| 6, 7 | Dirt | 60 | 410 | .94 | .003, .004 |
| 8, 9 | Tunnel | 170 | 200 | .30 | 0 |
| 10 | Snow | 100 | 370 | .96 | .00004 |
| 11 | Snow, second type | 100 | 100 | .96 | .001 |
| 12 | Wet | 120 | 200 | .60 | .00005 |
| 13 | Wet, second type | 110 | 300 | .60 | .00006 |

## Walls and other cars

Walls push the car out and take speed. **They never turn it.** 0x2F378 tests four corners, 1 m to each side and 1.45 m ahead and behind. Each tick the push is a tenth of the last push plus four times the new contact, and the speed loss is 1.5 times the push. Hitting the Desert barrier at a fixed heading of 10 degrees took the Escort from 165 to 136 km/h in 2.5 s. At 40 degrees it went from 139 to 62 km/h in 3.6 s.

### Hits between cars

[contact_model.py](contact_model.py) does all of this. 0x34BC runs once per tick and tests every pair of cars.

1. Each car is a box centered on its position: 1 m up and down, 0.875 to 0.91 m to each side and 1.86 to 2.22 m to each end, depending on the body. The box follows the car's pitch, roll and slide (0x9D8C).
2. The game finds every point where an edge of one box passes through a face of the other, and averages them (0x995C, 0x8874).
3. From that middle point it draws a line along the direction between the two car centers, and finds where the line leaves each box (0x9458). The stretch between those two points is the overlap. Both cars get it, in opposite directions.

What a car does with the overlap:

| | Player (0x3239C) | Rival (0x3298C) |
|---|---|---|
| Push kept each tick | 80% | 40% |
| Share of the overlap added | 10% | 20% |
| Speed lost | 0.2 times the push, each tick | none |
| Exception | none | the push is dropped unless the rival is ahead on the track, by less than 20 path points |

The push moves the position directly. **A hit never turns a car**, there is no mass, and closing speed only matters through how deep the cars get. Steady contact settles at a push of half the overlap per tick for the player. A car touching several others only reacts to the first one.

Nothing blocks the cars, so they sink into each other at speed. In the Godot port a 60 km/h rear-end difference reaches 0.6 m. Head on at 120 km/h each they reach 2.3 m and slide past each other.

Above 0.03 m per tick of added push, and more than a second after the last one, the game plays one of four hit sounds, picked by the direction of the nearest rival.

## Height, jumps and suspension

These come from a second simulation in 0x2FBFC. It moves the body up and down, pitches it and rolls it. It affects handling in one way: whether all four wheels are off the ground.

- Gravity is 16.0 m/s², about 1.6 times real. A test drop measured 16.01.
- Each wheel spring gives `8.894 * c + 15 * (c - stored)` for compression `c` up to 0.2 m, then 500 per extra meter. The body has a mass of 1000 in units where force is multiplied by 0.001 per tick. The car rests at 0.125 m.
- During a slide the outer wheels get up to 0.1 m of extra compression, which leans the body.
- With all four wheels in the air, heading is locked, speed is held exactly, brakes do nothing and the gearbox goes to neutral. Revs rise with the gas, and landing with high revs causes wheelspin.

## Using this in a new game

The feel comes from five choices:

1. Store a slide angle instead of deriving one from tire forces.
2. Let the slide steer the car, so a held drift follows the bend.
3. Make the gas hold the slide on loose ground, and lifting off end it.
4. Delay the effect of the gas more in higher gears.
5. Keep speed separate from grip, so a slide costs almost nothing. A full slide costs about 1 m/s per second.

The camera and the width of the road matter as much. [camera.md](camera.md) has both.

## How this was checked

- [check_handling.py](check_handling.py) runs the game's own 0x39AC8 in a PowerPC emulator next to the model, with random cars, courses, surfaces, pedals, gears, jumps and contacts. 40 drives of 1,500 ticks match, with a largest slide difference of 0.02 units and speed difference of 0.00005 m/s. Run it with `python3 check_handling.py /path/to/srally2.zip`.
- In MAME races with the Escort on automatic, every compared tick matched on Desert (472), Mountain (226) and Snowy (300). The Desert run included dirt, wall contact and braking. The model then ran 351 Desert ticks on its own, taking inputs, surfaces and wall pushes from the recording, and ended at 55.65 km/h, the same as the game.
- The game's full car update (0x2FBFC), run outside MAME from a memory snapshot, reproduced 260 live Desert ticks, walls included.

- [check_contact.py](check_contact.py) runs the game's own hit code (0x9D8C, 0x3239C and 0x322F8) the same way on 20,000 random pairs of cars. It always agreed with the model on whether they touch. Of the 11,756 that touch, all but 21 agree within 2 mm; the largest gap is 0.11 m, where a corner lies right on an edge. Run it with `python3 check_contact.py /path/to/srally2.zip`.
- In four Desert races in MAME, a rival was placed against the moving player several times, ahead, beside and behind. The model gave the same overlap within 6 mm on all 125 ticks of contact and the same player push on all 1,759 ticks. The rival's push matched too while it was ahead on the track, and stayed at zero otherwise.

**Not seen in a live race:** the other seven cars, manual gears, the handbrake, water, snow, wet and tunnel surfaces, and Riviera. Those rest on the emulator comparison. Two inputs were not exercised: the linked catch-up boost, which raises top speed and is covered in [opponents](opponents-and-linked-play.md), and special game modes that take control away from the player.
