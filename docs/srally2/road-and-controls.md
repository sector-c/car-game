# Road grip, controls and yaw

> **Not used in a race.** This file describes a leftover tuning-menu model that the game never starts. See [handling](handling.md) for the physics that runs.

Static analysis of the arcade 20632–20635 program. V denotes the vehicle, W one [wheel record](wheel-contact.md). Addresses are hexadecimal. The clearest explanation for mixed-surface handling is in 0x58F80, called at 0x594C4 between the suspension and drive updates.

## How four contacts become one road setting

At 0x593A0–0x593C4 the low three bits of a context value select a pointer from 0xF4B98. The five distinct targets from 0x136DD0 through 0x136FD0 have byte-identical initial values. Each contains sixteen pairs of floats. The menu at 0x5A440–0x5A648 names fourteen of them.

| Decimal ID | Menu name | Grip | Decay |
|---|---|---:|---:|
| 0, 1 | TARMAC, TARMAC2 | 1 | 1 |
| 2, 3 | GRAVEL, GRAVEL2 | .84 | 1 |
| 4, 5 | WATER, WATER2 | .38 | 1 |
| 6, 7 | DIRT, DIRT2 | .60 | 1 |
| 8, 9 | TUNNEL, TUNNEL2 | 1 | 1 |
| 10 | SNOW | .90 | 1 |
| 11 | SNOW2 | 1 | .99 |
| 12 | WET | .88 | 1 |
| 13 | WET2 | 1 | 1 |
| 14, 15 | Unnamed | .92 | 1 |

The loop uses each wheel's low-nibble ID at W+0x30 and suspension response L at W+0x10. At 0x5904C–0x590E8 it sums L times each road coefficient, then divides both sums by total L. If total L is at or below the tiny threshold at 0xF4BBC, it copies the pair for the **highest numeric ID** among the four wheels. No separate high-flag check occurs in this loop. The earlier contact fallback normally contributes zero weight.

For two wheels on tarmac and two in water, equal loads give .69 grip. If the tarmac pair bears 75% of the load, grip rises to .845. With the water wheels completely unloaded it reaches 1. This is one shared coefficient. The front and rear calculations at 0x55C3C and 0x55E04 multiply it by their respective base grip and load terms. This alone does not establish an independent left/right friction force.

| Vehicle field | Meaning |
|---|---|
| +0xF0 | Bit i set when wheel i has positive suspension response |
| +0xF8 | Four surface IDs packed in nibbles, wheel 0 lowest |
| +0xFC | Bit set for each ID present, even if unloaded |
| +0x100 | Highest numeric ID |
| +0x104 | Surface bitset masked with 0x30, covering WATER and WATER2 |
| +0x13C | Road table pointer |
| +0x140, +0x144 | Blended grip and decay |

This resolves the [body integration](body-integration.md) branch at 0x54D9C. With no positive suspension response the downward decrement is 1.9 × s. Otherwise it is s. In mode 1 the grounded horizontal multiplier is blended decay × AIR DECAY. With the observed .998 preset and all wheels on SNOW2, that product is .98802 per application.

## Steering and drive

At 0x2D5C–0x2E48 the input byte is centered on 128, limited to ±80 and multiplied by −.0175 with sign restored. The steering scale starts at .4 (0x55874). The vehicle update calls 0x558B0 at 0x550F8, writing the product to V+0x420. Combined, these stages give approximately −.007 radians per input count, reaching ±.56 radians (32.1 degrees) at bytes 48 and 208. This assumes no intervening input override.

The routine at 0x5635C reads the next input channel and drivetrain state. At 0x56488–0x564AC it multiplies FINAL by the selected ratio. For preset C, indices 1–4 yield 10.5, 6, 4.5 and 3.75. Index 0 uses a separate 1.0 entry before multiplication. The meaning of index 0 depends on the state branch.

At 0x569CC POWER ADJUST scales the intermediate result before a signed correction. At 0x559B8–0x55A00, if at least one wheel on each axle has positive response, FRONT RATE splits the scaled drive term. The observed .25 initializes shares of .25 and .75. If either axle lacks contact both terms are zero at this stage. Later operations further modify them. A .25 share is not a guaranteed percentage of final tire force.

## Drift and yaw correction — execution unresolved

The standalone routine at 0x589D8 contains both tuning fields. A scan of the reconstructed main image found no direct relative PowerPC branch to its entry. The traced body update at 0x54624 already performs some related corrections. Do not assume the following block runs during a race.

At 0x58C7C–0x58CD8 the code updates the Y angular increment at V+0x414. With h = V+0xAC, d = V+0xA8, and p = V+0xC8, the arithmetic is

```text
if h > 0.0462963:
    yaw -= DRIFT_ADJUST * d
yaw *= 1 - YAW_ADJUST * (0.8 + 0.2 * p)
```

At 0x5940C–0x59490, h is the horizontal magnitude of local motion. At 0x59570–0x595A0, d is a difference of successive direction angles above a low-speed threshold, otherwise zero. At 0x595B4 the routine saves h into p. The drift term therefore uses a change in direction angle. It does not directly read the steering wheel. Confirm execution with a breakpoint on 0x58C94 before treating this as active assistance.

## Reproduction

Run [probe_road.py](probe_road.py) beside [verify_vehicle.py](verify_vehicle.py) with `python3 probe_road.py /path/to/srally2.zip`. It checks table equality, five synthetic wheel cases and steering endpoints, then prints the gear products. These checks exercise reconstructed formulas against ROM constants. Live course IDs, execution frequency and indirect calls remain unverified.
