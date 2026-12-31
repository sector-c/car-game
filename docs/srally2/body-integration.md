# From wheel contact to body motion

> **Not used in a race.** This file describes a leftover tuning-menu model that the game never starts. See [handling](handling.md) for the physics that runs.

The [wheel trace](wheel-contact.md) ends with a three-component response per wheel. The arcade program uses each response twice. Its sum pushes the car, and its offset from the body origin determines how it rotates the car. This explains one way two selectors can feel different even with the [same tuning preset](vehicle-physics.md).

## A controlled comparison

With steering at zero, apply +1 along X to both front wheels and −1 to both rear wheels. The net push cancels. The front and rear turning effects add. In a separate test apply +1 along Y at wheel 0 and −1 at wheel 1. The table gives the signed change in angular increment for each test, before angle correction. Inputs are synthetic and use internal units.

| Selector | Wheelbase | Yaw test | Roll test |
|---|---:|---:|---:|
| 0, 5 | 2.534 | −0.001949 | +0.003360 |
| 1 | 2.475 | −0.001904 | +0.003480 |
| 2, 6 | 2.555 | −0.002229 | +0.005633 |
| 3 | 2.152 | −0.001655 | +0.003440 |
| 4, 7 | 2.612 | −0.002009 | +0.003400 |

Selector 2 turns about 35% more than selector 3 in the yaw test. The difference combines a longer lever arm with a larger yaw multiplier. Selector 4 has the longest wheelbase but a smaller multiplier than 2. Selector-to-car names remain provisional.

## Trace through the executable

All offsets are hexadecimal in the reconstructed program. V denotes the vehicle base. W is V + 0x210 + 0x70 × wheel index.

| Call site | Destination | Observed operation |
|---|---|---|
| 0x55100 | 0x544BC | Builds orientation and predicted transforms using position plus linear increment and angles plus angular increment. Converts V+0x3EC into the local vector at V+0x3F8. |
| 0x55118 | 0x58720 | Computes wheel contact and suspension, then adjusts the response for grip. |
| 0x552A4 | 0x54624 | Combines wheel vectors and integrates the body. |

Between contact and integration, the caller clears V+0xD8 and V+0xE4 from a zero vector at 0xF85B8, then adds inputs to V+0xD8. Follow these separately when interpreting acceleration.

### Wheel contribution

At 0x54664–0x54708 the front responses at W+0x64 are transformed using V+0x420. The rear pair is copied directly. Call the resulting vectors F and the local offsets at W+0x34 r. The program computes the following, using conventional right-handed cross product notation.

```text
M = sum(F cross r) + V[0xE4]
P = transform(V[0x45C], sum(F)) + V[0xD8]
```

Order matters. At 0x54760–0x54780 the first component is r.z × F.y − r.y × F.z. Reversing the operands flips all signs. The four moments are summed by 0x54A00. Only the linear sum goes through the body transform at 0x54B00–0x54B24.

### Applying mass and inertia

The final four floats of the selector record have concrete uses. The names mass and inverse inertia describe their roles in these equations. Physical units remain unverified.

| Field | Operation | Initial values |
|---|---|---|
| V+0x178 | Divisor for all linear components | 1000 across indexed records |
| V+0x17C | X moment gain | .001 |
| V+0x180 | Y moment gain | .000436300 for 2 and 6, .000384615 otherwise |
| V+0x184 | Z moment gain | .00333333 for 2 and 6, .002 otherwise |

At 0x54C14 the menu field I.Y ADJUST (V+0x1A4) multiplies the Y gain only. The operation uses a temporary copy, so it does not compound every step.

```text
angular_increment += M * (gainX, gainY * IY_adjust, gainZ)  # componentwise
linear_increment  += P / mass
```

The angular result is stored at V+0x410 and linear at V+0x3EC. The routine adds increments directly to angles and position later. Do not multiply these values by a second timestep when reproducing this block.

### Gravity, decay and angle correction

At 0x54D9C–0x54DD4 the vertical increment loses 1.9 × s if V+0xF0 is zero and s otherwise. The scalar s starts near 1/300. Its presence alone does not prove an update frequency.

The word at 0x22CF80 selects the horizontal rule at 0x54DD8. Its gameplay meaning is still open.

| Value | Effect on X and Z increments |
|---|---|
| 1 | If V+0xF0 is nonzero, multiply by V+0x144 times AIR DECAY (V+0x1C4). Otherwise retain both. |
| 2 | Multiply by .987. |
| Other | Clear both. |

At 0x54E68–0x54EE4 a sign test gates a correction to the Z angle. When active it subtracts BUMP ADJUST (V+0x1CC) times angle × abs(angle). At 0x54EE8–0x55030 the three angles at V+0x404 receive the updated angular increments and a single ±2π correction if outside [−π, π]. At 0x55034–0x55098 position at V+0x3D4 receives the updated linear increment.

## Verification and limits

Run `python3 probe_body.py /path/to/srally2.zip` beside [verify_vehicle.py](verify_vehicle.py). The [probe](probe_body.py) covers the wheel contribution through the two increment updates with identity transforms, zero steering and zero auxiliary inputs. It checks cancellation, sign reversal and equal lateral push for all eight selectors.

A separate local arithmetic check replayed the disassembled instructions from 0x54660 through 0x54D98 with identity transform stubs. All 80 seeded wheel input sets agreed with the probe within 1e−9 using double precision. This checks operand order and data flow. It does not emulate PowerPC rounding or verify live gameplay.

Next targets are the producers of V+0xF0 and V+0x144, the mode word at 0x22CF80, and how propulsion enters V+0xD8. Those determine how much of the isolated response survives a complete update.
